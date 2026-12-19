# Copyright (c) 2020 Nekokatt
# Copyright (c) 2021-present davfsa
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
"""Implementation for a singleton bot event factory."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("EventFactoryImpl",)

import datetime
import types
import typing

import msgspec

from hikari import applications as application_models
from hikari import auto_mod as auto_mod_models
from hikari import channels as channel_models
from hikari import colors
from hikari import emojis as emojis_models
from hikari import guilds as guild_models
from hikari import snowflakes
from hikari import stickers as sticker_models
from hikari import users as user_models
from hikari.api import event_factory
from hikari.events import application_events
from hikari.events import auto_mod_events
from hikari.events import channel_events
from hikari.events import guild_events
from hikari.events import interaction_events
from hikari.events import lifetime_events
from hikari.events import member_events
from hikari.events import message_events
from hikari.events import monetization_events
from hikari.events import poll_events
from hikari.events import reaction_events
from hikari.events import role_events
from hikari.events import scheduled_events
from hikari.events import shard_events
from hikari.events import stage_events
from hikari.events import typing_events
from hikari.events import user_events
from hikari.events import voice_events
from hikari.impl import entity_factory as entity_factory_impl
from hikari.interactions import base_interactions
from hikari.internal import collections
from hikari.internal import data_binding
from hikari.internal import structs
from hikari.internal import time
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    from hikari import invites as invite_models
    from hikari import messages as messages_models
    from hikari import presences as presences_models
    from hikari import traits
    from hikari import voices as voices_models
    from hikari.api import shard as gateway_shard

_REQUEST_GUILD_MEMBERS_OPCODE: typing.Final[int] = 8

_INTERACTION_EVENTS_MAP: dict[base_interactions.InteractionType, type[interaction_events.InteractionCreateEvent]] = {
    base_interactions.InteractionType.APPLICATION_COMMAND: interaction_events.CommandInteractionCreateEvent,
    base_interactions.InteractionType.AUTOCOMPLETE: interaction_events.AutocompleteInteractionCreateEvent,
    base_interactions.InteractionType.MESSAGE_COMPONENT: interaction_events.ComponentInteractionCreateEvent,
    base_interactions.InteractionType.MODAL_SUBMIT: interaction_events.ModalInteractionCreateEvent,
}


class _GuildIdPayload(msgspec.Struct):
    guild_id: snowflakes.Snowflake


_PresencePayloadT = typing.TypeVar("_PresencePayloadT", msgspec.Raw, dict[str, typing.Any])


class _MemberChunkPayload(msgspec.Struct, typing.Generic[_PresencePayloadT], kw_only=True):
    guild_id: snowflakes.Snowflake
    chunk_index: int
    chunk_count: int
    members: list[guild_models.Member]
    # These IDs may be ints or strings depending on whether they're over a certain value.
    not_found: list[snowflakes.Snowflake] = msgspec.field(default_factory=list[snowflakes.Snowflake])
    # Raw payloads keep each presence raw, so the entity factory decodes it straight from the bytes.
    presences: list[_PresencePayloadT] = msgspec.field(default_factory=list[_PresencePayloadT])
    nonce: str | None = None


class _PresenceUserPayload(msgspec.Struct):
    user: dict[str, typing.Any]


# Event payloads decode the same way from a dict or straight from the raw JSON bytes.


class _TypingStartPayload(msgspec.Struct, kw_only=True):
    channel_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake | None = None
    user_id: snowflakes.Snowflake | None = None
    # Seconds, not milliseconds
    timestamp: int
    member: entity_factory_impl._NestedMemberWire | None = None  # pyright: ignore[reportPrivateUsage]

    def __post_init__(self) -> None:
        if self.member is not None and self.guild_id is not None:
            self.member.finish(self.guild_id)


class _ReactionEmojiPayload(msgspec.Struct, kw_only=True):
    id: snowflakes.Snowflake | None = None
    name: str | None = None
    animated: bool = False

    def split(self) -> tuple[snowflakes.Snowflake | None, str | emojis_models.UnicodeEmoji | None]:
        if self.id is not None:
            return self.id, self.name

        if self.name is None:
            msg = "name"
            raise KeyError(msg)

        return None, emojis_models.UnicodeEmoji(self.name)


class _ReactionAddPayload(msgspec.Struct, kw_only=True):
    channel_id: snowflakes.Snowflake
    message_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake | None = None
    user_id: snowflakes.Snowflake | None = None
    member: entity_factory_impl._NestedMemberWire | None = None  # pyright: ignore[reportPrivateUsage]
    emoji: _ReactionEmojiPayload
    burst: bool = False
    burst_colors: list[str] = msgspec.field(default_factory=list[str])

    def __post_init__(self) -> None:
        if self.member is not None:
            if self.guild_id is None:
                msg = "guild_id"
                raise KeyError(msg)

            self.member.finish(self.guild_id)


class _ReactionRemovePayload(msgspec.Struct, kw_only=True):
    channel_id: snowflakes.Snowflake
    message_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake | None = None
    user_id: snowflakes.Snowflake
    emoji: _ReactionEmojiPayload
    burst: bool = False


class _ReactionRemoveEmojiPayload(msgspec.Struct, kw_only=True):
    channel_id: snowflakes.Snowflake
    message_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake | None = None
    emoji: _ReactionEmojiPayload


class _MessageIdsPayload(msgspec.Struct, kw_only=True):
    channel_id: snowflakes.Snowflake
    message_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake | None = None


class _GuildUserPayload(msgspec.Struct, kw_only=True):
    guild_id: snowflakes.Snowflake
    user: user_models.UserImpl


class _RolePayload(msgspec.Struct, kw_only=True):
    guild_id: snowflakes.Snowflake
    role: entity_factory_impl._RoleWire  # pyright: ignore[reportPrivateUsage]

    def __post_init__(self) -> None:
        msgspec.structs.force_setattr(self.role, "guild_id", self.guild_id)


class _EmojisUpdatePayload(msgspec.Struct, kw_only=True):
    guild_id: snowflakes.Snowflake
    emojis: list[emojis_models.KnownCustomEmoji]

    def __post_init__(self) -> None:
        for emoji in self.emojis:
            msgspec.structs.force_setattr(emoji, "guild_id", self.guild_id)


class _StickersUpdatePayload(msgspec.Struct, kw_only=True):
    guild_id: snowflakes.Snowflake
    stickers: list[sticker_models.GuildSticker]


class _ThreadDeletePayload(msgspec.Struct, kw_only=True):
    id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake
    parent_id: snowflakes.Snowflake
    type: channel_models.ChannelType


class _GuildChannelIdsPayload(msgspec.Struct, kw_only=True):
    guild_id: snowflakes.Snowflake
    channel_id: snowflakes.Snowflake


class _PinsUpdatePayload(msgspec.Struct, kw_only=True):
    channel_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake | None = None
    last_pin_timestamp: datetime.datetime | None = None


class _IntegrationDeletePayload(msgspec.Struct, kw_only=True):
    id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake
    application_id: snowflakes.Snowflake | None = None


class _ScheduledEventUserPayload(msgspec.Struct, kw_only=True):
    guild_scheduled_event_id: snowflakes.Snowflake
    user_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake


class _PollVotePayload(msgspec.Struct, kw_only=True):
    user_id: snowflakes.Snowflake
    channel_id: snowflakes.Snowflake
    message_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake | None = None
    answer_id: int


class _VoiceServerUpdatePayload(msgspec.Struct, kw_only=True):
    token: str
    guild_id: snowflakes.Snowflake
    endpoint: str | None


class EventFactoryImpl(event_factory.EventFactory):
    """Implementation for a single-application bot event factory."""

    __slots__: typing.Sequence[str] = ("_app",)

    def __init__(self, app: traits.RESTAware) -> None:
        self._app = app

    ######################
    # APPLICATION EVENTS #
    ######################

    @typing_extensions.override
    def deserialize_application_command_permission_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> application_events.ApplicationCommandPermissionsUpdateEvent:
        permissions = self._app.entity_factory.deserialize_guild_command_permissions(payload)
        return application_events.ApplicationCommandPermissionsUpdateEvent(
            app=self._app, shard=shard, permissions=permissions
        )

    ##################
    # CHANNEL EVENTS #
    ##################

    @typing_extensions.override
    def deserialize_guild_channel_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> channel_events.GuildChannelCreateEvent:
        channel = self._app.entity_factory.deserialize_channel(payload)
        assert isinstance(channel, channel_models.PermissibleGuildChannel), (
            "CHANNEL_CREATE events for threads and DMS are undocumented behaviour"
        )
        return channel_events.GuildChannelCreateEvent(app=self._app, shard=shard, channel=channel)

    @typing_extensions.override
    def deserialize_guild_channel_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject,
        *,
        old_channel: channel_models.PermissibleGuildChannel | None = None,
    ) -> channel_events.GuildChannelUpdateEvent:
        channel = self._app.entity_factory.deserialize_channel(payload)
        assert isinstance(channel, channel_models.PermissibleGuildChannel), (
            "CHANNEL_UPDATE events for threads and DMS are undocumented behaviour"
        )
        return channel_events.GuildChannelUpdateEvent(
            app=self._app, shard=shard, channel=channel, old_channel=old_channel
        )

    @typing_extensions.override
    def deserialize_guild_channel_delete_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> channel_events.GuildChannelDeleteEvent:
        channel = self._app.entity_factory.deserialize_channel(payload)
        assert isinstance(channel, channel_models.PermissibleGuildChannel), (
            "CHANNEL_DELETE events for threads and DMS are undocumented behaviour"
        )
        return channel_events.GuildChannelDeleteEvent(app=self._app, shard=shard, channel=channel)

    @typing_extensions.override
    def deserialize_channel_pins_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> channel_events.PinsUpdateEvent:
        pins = structs.load(payload, _PinsUpdatePayload)

        if pins.guild_id is not None:
            return channel_events.GuildPinsUpdateEvent(
                app=self._app,
                shard=shard,
                channel_id=pins.channel_id,
                guild_id=pins.guild_id,
                last_pin_timestamp=pins.last_pin_timestamp,
            )

        return channel_events.DMPinsUpdateEvent(
            app=self._app, shard=shard, channel_id=pins.channel_id, last_pin_timestamp=pins.last_pin_timestamp
        )

    @typing_extensions.override
    def deserialize_guild_thread_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> channel_events.GuildThreadCreateEvent:
        channel = self._app.entity_factory.deserialize_guild_thread(payload)
        return channel_events.GuildThreadCreateEvent(app=self._app, shard=shard, thread=channel)

    @typing_extensions.override
    def deserialize_guild_thread_access_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> channel_events.GuildThreadAccessEvent:
        channel = self._app.entity_factory.deserialize_guild_thread(payload)
        return channel_events.GuildThreadAccessEvent(app=self._app, shard=shard, thread=channel)

    @typing_extensions.override
    def deserialize_guild_thread_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject,
        *,
        old_thread: channel_models.GuildThreadChannel | None = None,
    ) -> channel_events.GuildThreadUpdateEvent:
        channel = self._app.entity_factory.deserialize_guild_thread(payload)
        return channel_events.GuildThreadUpdateEvent(app=self._app, shard=shard, thread=channel, old_thread=old_thread)

    @typing_extensions.override
    def deserialize_guild_thread_delete_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> channel_events.GuildThreadDeleteEvent:
        thread = structs.load(payload, _ThreadDeletePayload)
        return channel_events.GuildThreadDeleteEvent(
            app=self._app,
            shard=shard,
            thread_id=thread.id,
            guild_id=thread.guild_id,
            parent_id=thread.parent_id,
            type=thread.type,
        )

    @typing_extensions.override
    def deserialize_thread_members_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> channel_events.ThreadMembersUpdateEvent:
        guild_id = snowflakes.Snowflake(payload["guild_id"])

        added_members: dict[snowflakes.Snowflake, channel_models.ThreadMember] = {}
        guild_members: dict[snowflakes.Snowflake, guild_models.Member] = {}
        guild_presences: dict[snowflakes.Snowflake, presences_models.MemberPresence] = {}
        if raw_added_members := payload.get("added_members"):
            for member_payload in raw_added_members:
                member = self._app.entity_factory.deserialize_thread_member(member_payload)
                added_members[member.user_id] = member
                if guild_member_payload := member_payload.get("member"):
                    guild_members[member.user_id] = self._app.entity_factory.deserialize_member(
                        guild_member_payload, guild_id=guild_id
                    )

                if presence_payload := member_payload.get("presence"):
                    guild_presences[member.user_id] = self._app.entity_factory.deserialize_member_presence(
                        presence_payload, guild_id=guild_id
                    )

        if raw_removed_members := payload.get("removed_member_ids"):
            removed_member_ids = [snowflakes.Snowflake(m) for m in raw_removed_members]

        else:
            removed_member_ids = []

        return channel_events.ThreadMembersUpdateEvent(
            app=self._app,
            shard=shard,
            thread_id=snowflakes.Snowflake(payload["id"]),
            guild_id=guild_id,
            added_members=added_members,
            removed_member_ids=removed_member_ids,
            approximate_member_count=payload["member_count"],
            guild_members=guild_members,
            guild_presences=guild_presences,
        )

    @typing_extensions.override
    def deserialize_thread_list_sync_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> channel_events.ThreadListSyncEvent:
        guild_id = snowflakes.Snowflake(payload["guild_id"])
        channel_ids: list[snowflakes.Snowflake] | None = None
        if raw_channel_ids := payload.get("channel_ids"):
            channel_ids = [snowflakes.Snowflake(x) for x in raw_channel_ids]

        members = {m.thread_id: m for m in map(self._app.entity_factory.deserialize_thread_member, payload["members"])}
        threads: dict[snowflakes.Snowflake, channel_models.GuildThreadChannel] = {}
        for thread_payload in payload["threads"]:
            thread_id = snowflakes.Snowflake(thread_payload["id"])
            thread = self._app.entity_factory.deserialize_guild_thread(
                thread_payload, guild_id=guild_id, member=members.get(thread_id)
            )
            threads[thread.id] = thread

        return channel_events.ThreadListSyncEvent(
            app=self._app, shard=shard, guild_id=guild_id, channel_ids=channel_ids, threads=threads
        )

    @typing_extensions.override
    def deserialize_webhook_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> channel_events.WebhookUpdateEvent:
        ids = structs.load(payload, _GuildChannelIdsPayload)
        return channel_events.WebhookUpdateEvent(
            app=self._app, shard=shard, channel_id=ids.channel_id, guild_id=ids.guild_id
        )

    @typing_extensions.override
    def deserialize_invite_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> channel_events.InviteCreateEvent:
        invite = self._app.entity_factory.deserialize_invite_with_metadata(payload)
        return channel_events.InviteCreateEvent(app=self._app, shard=shard, invite=invite)

    @typing_extensions.override
    def deserialize_invite_delete_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject,
        *,
        old_invite: invite_models.InviteWithMetadata | None = None,
    ) -> channel_events.InviteDeleteEvent:
        return channel_events.InviteDeleteEvent(
            app=self._app,
            shard=shard,
            code=payload["code"],
            channel_id=snowflakes.Snowflake(payload["channel_id"]),
            guild_id=snowflakes.Snowflake(payload["guild_id"]),
            old_invite=old_invite,
        )

    #################
    # TYPING EVENTS #
    ##################

    @typing_extensions.override
    def deserialize_typing_start_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> typing_events.TypingEvent:
        typing_start = structs.convert(payload, _TypingStartPayload, self._app)
        timestamp = time.unix_epoch_to_datetime(typing_start.timestamp, is_millis=False)

        if typing_start.guild_id is not None:
            if typing_start.member is None:
                msg = "member"
                raise KeyError(msg)

            return typing_events.GuildTypingEvent(
                app=self._app,
                shard=shard,
                channel_id=typing_start.channel_id,
                guild_id=typing_start.guild_id,
                timestamp=timestamp,
                member=typing_start.member,
            )

        if typing_start.user_id is None:
            msg = "user_id"
            raise KeyError(msg)

        return typing_events.DMTypingEvent(
            app=self._app,
            shard=shard,
            channel_id=typing_start.channel_id,
            user_id=typing_start.user_id,
            timestamp=timestamp,
        )

    ################
    # GUILD EVENTS #
    ################

    @typing_extensions.override
    def deserialize_guild_available_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> guild_events.GuildAvailableEvent:
        guild_information = self._app.entity_factory.deserialize_gateway_guild(payload, user_id=shard.get_user_id())
        return guild_events.GuildAvailableEvent(
            app=self._app,
            shard=shard,
            guild=guild_information.guild(),
            emojis=guild_information.emojis(),
            roles=guild_information.roles(),
            channels=guild_information.channels(),
            members=guild_information.members(),
            presences=guild_information.presences(),
            stickers=guild_information.stickers(),
            threads=guild_information.threads(),
            voice_states=guild_information.voice_states(),
        )

    @typing_extensions.override
    def deserialize_guild_join_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> guild_events.GuildJoinEvent:
        guild_information = self._app.entity_factory.deserialize_gateway_guild(payload, user_id=shard.get_user_id())
        return guild_events.GuildJoinEvent(
            app=self._app,
            shard=shard,
            guild=guild_information.guild(),
            emojis=guild_information.emojis(),
            roles=guild_information.roles(),
            channels=guild_information.channels(),
            members=guild_information.members(),
            presences=guild_information.presences(),
            stickers=guild_information.stickers(),
            threads=guild_information.threads(),
            voice_states=guild_information.voice_states(),
        )

    @typing_extensions.override
    def deserialize_guild_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject,
        *,
        old_guild: guild_models.GatewayGuild | None = None,
    ) -> guild_events.GuildUpdateEvent:
        guild_information = self._app.entity_factory.deserialize_gateway_guild(payload, user_id=shard.get_user_id())
        return guild_events.GuildUpdateEvent(
            app=self._app,
            shard=shard,
            guild=guild_information.guild(),
            emojis=guild_information.emojis(),
            roles=guild_information.roles(),
            stickers=guild_information.stickers(),
            old_guild=old_guild,
        )

    @typing_extensions.override
    def deserialize_guild_leave_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject,
        *,
        old_guild: guild_models.GatewayGuild | None = None,
    ) -> guild_events.GuildLeaveEvent:
        return guild_events.GuildLeaveEvent(
            app=self._app, shard=shard, guild_id=snowflakes.Snowflake(payload["id"]), old_guild=old_guild
        )

    @typing_extensions.override
    def deserialize_guild_unavailable_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> guild_events.GuildUnavailableEvent:
        return guild_events.GuildUnavailableEvent(
            app=self._app, shard=shard, guild_id=snowflakes.Snowflake(payload["id"])
        )

    @typing_extensions.override
    def deserialize_guild_ban_add_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> guild_events.BanCreateEvent:
        ban = structs.convert(payload, _GuildUserPayload, self._app)
        return guild_events.BanCreateEvent(app=self._app, shard=shard, guild_id=ban.guild_id, user=ban.user)

    @typing_extensions.override
    def deserialize_guild_ban_remove_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> guild_events.BanDeleteEvent:
        ban = structs.convert(payload, _GuildUserPayload, self._app)
        return guild_events.BanDeleteEvent(app=self._app, shard=shard, guild_id=ban.guild_id, user=ban.user)

    @typing_extensions.override
    def deserialize_guild_emojis_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_emojis: typing.Sequence[emojis_models.KnownCustomEmoji] | None = None,
    ) -> guild_events.EmojisUpdateEvent:
        update = structs.convert(payload, _EmojisUpdatePayload, self._app)
        return guild_events.EmojisUpdateEvent(
            app=self._app, shard=shard, guild_id=update.guild_id, emojis=update.emojis, old_emojis=old_emojis
        )

    @typing_extensions.override
    def deserialize_guild_stickers_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_stickers: typing.Sequence[sticker_models.GuildSticker] | None = None,
    ) -> guild_events.StickersUpdateEvent:
        update = structs.convert(payload, _StickersUpdatePayload, self._app)
        return guild_events.StickersUpdateEvent(
            app=self._app, shard=shard, guild_id=update.guild_id, stickers=update.stickers, old_stickers=old_stickers
        )

    @typing_extensions.override
    def deserialize_integration_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> guild_events.IntegrationCreateEvent:
        return guild_events.IntegrationCreateEvent(
            app=self._app, shard=shard, integration=self._app.entity_factory.deserialize_integration(payload)
        )

    @typing_extensions.override
    def deserialize_integration_delete_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> guild_events.IntegrationDeleteEvent:
        integration = structs.load(payload, _IntegrationDeletePayload)
        return guild_events.IntegrationDeleteEvent(
            id=integration.id,
            app=self._app,
            shard=shard,
            guild_id=integration.guild_id,
            application_id=integration.application_id,
        )

    @typing_extensions.override
    def deserialize_integration_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> guild_events.IntegrationUpdateEvent:
        return guild_events.IntegrationUpdateEvent(
            app=self._app, shard=shard, integration=self._app.entity_factory.deserialize_integration(payload)
        )

    @typing_extensions.override
    def deserialize_presence_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_presence: presences_models.MemberPresence | None = None,
    ) -> guild_events.PresenceUpdateEvent:
        presence = self._app.entity_factory.deserialize_member_presence(payload)

        if isinstance(payload, msgspec.Raw):
            user_payload = structs.load(payload, _PresenceUserPayload).user
        else:
            user_payload = payload["user"]

        user: user_models.PartialUser | None = None
        # Here we're told that the only guaranteed field is "id", so if we only get 1 field in the user payload then
        # then we've only got an ID and there's no reason to form a user object.
        if len(user_payload) > 1:
            user = structs.convert(user_payload, user_models.PartialUserImpl, self._app)
        return guild_events.PresenceUpdateEvent(
            app=self._app, shard=shard, presence=presence, user=user, old_presence=old_presence
        )

    @typing_extensions.override
    def deserialize_audit_log_entry_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> guild_events.AuditLogEntryCreateEvent:
        return guild_events.AuditLogEntryCreateEvent(
            app=self._app, shard=shard, entry=self._app.entity_factory.deserialize_audit_log_entry(payload)
        )

    ######################
    # INTERACTION EVENTS #
    ######################

    @typing_extensions.override
    def deserialize_interaction_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> interaction_events.InteractionCreateEvent:
        interaction = self._app.entity_factory.deserialize_interaction(payload)

        return _INTERACTION_EVENTS_MAP[interaction.type](shard=shard, interaction=interaction)

    #################
    # MEMBER EVENTS #
    #################

    @typing_extensions.override
    def deserialize_guild_member_add_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> member_events.MemberCreateEvent:
        member = self._app.entity_factory.deserialize_member(payload)
        return member_events.MemberCreateEvent(app=self._app, shard=shard, member=member)

    @typing_extensions.override
    def deserialize_guild_member_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_member: guild_models.Member | None = None,
    ) -> member_events.MemberUpdateEvent:
        member = self._app.entity_factory.deserialize_member(payload)
        return member_events.MemberUpdateEvent(app=self._app, shard=shard, member=member, old_member=old_member)

    @typing_extensions.override
    def deserialize_guild_member_remove_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_member: guild_models.Member | None = None,
    ) -> member_events.MemberDeleteEvent:
        removed = structs.convert(payload, _GuildUserPayload, self._app)
        return member_events.MemberDeleteEvent(
            app=self._app, shard=shard, guild_id=removed.guild_id, user=removed.user, old_member=old_member
        )

    ###############
    # ROLE EVENTS #
    ###############

    @typing_extensions.override
    def deserialize_guild_role_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> role_events.RoleCreateEvent:
        role = structs.convert(payload, _RolePayload, self._app).role
        return role_events.RoleCreateEvent(app=self._app, shard=shard, role=role)

    @typing_extensions.override
    def deserialize_guild_role_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_role: guild_models.Role | None = None,
    ) -> role_events.RoleUpdateEvent:
        role = structs.convert(payload, _RolePayload, self._app).role
        return role_events.RoleUpdateEvent(app=self._app, shard=shard, role=role, old_role=old_role)

    @typing_extensions.override
    def deserialize_guild_role_delete_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject,
        *,
        old_role: guild_models.Role | None = None,
    ) -> role_events.RoleDeleteEvent:
        return role_events.RoleDeleteEvent(
            app=self._app,
            shard=shard,
            guild_id=snowflakes.Snowflake(payload["guild_id"]),
            role_id=snowflakes.Snowflake(payload["role_id"]),
            old_role=old_role,
        )

    ##########################
    # SCHEDULED EVENT EVENTS #
    ##########################

    @typing_extensions.override
    def deserialize_scheduled_event_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> scheduled_events.ScheduledEventCreateEvent:
        return scheduled_events.ScheduledEventCreateEvent(
            app=self._app, shard=shard, event=self._app.entity_factory.deserialize_scheduled_event(payload)
        )

    @typing_extensions.override
    def deserialize_scheduled_event_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> scheduled_events.ScheduledEventUpdateEvent:
        return scheduled_events.ScheduledEventUpdateEvent(
            app=self._app, shard=shard, event=self._app.entity_factory.deserialize_scheduled_event(payload)
        )

    @typing_extensions.override
    def deserialize_scheduled_event_delete_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> scheduled_events.ScheduledEventDeleteEvent:
        return scheduled_events.ScheduledEventDeleteEvent(
            app=self._app, shard=shard, event=self._app.entity_factory.deserialize_scheduled_event(payload)
        )

    @typing_extensions.override
    def deserialize_scheduled_event_user_add_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> scheduled_events.ScheduledEventUserAddEvent:
        user = structs.load(payload, _ScheduledEventUserPayload)
        return scheduled_events.ScheduledEventUserAddEvent(
            app=self._app,
            shard=shard,
            event_id=user.guild_scheduled_event_id,
            user_id=user.user_id,
            guild_id=user.guild_id,
        )

    @typing_extensions.override
    def deserialize_scheduled_event_user_remove_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> scheduled_events.ScheduledEventUserRemoveEvent:
        user = structs.load(payload, _ScheduledEventUserPayload)
        return scheduled_events.ScheduledEventUserRemoveEvent(
            app=self._app,
            shard=shard,
            event_id=user.guild_scheduled_event_id,
            user_id=user.user_id,
            guild_id=user.guild_id,
        )

    ###################
    # LIFETIME EVENTS #
    ###################

    @typing_extensions.override
    def deserialize_starting_event(self) -> lifetime_events.StartingEvent:
        return lifetime_events.StartingEvent(app=self._app)

    @typing_extensions.override
    def deserialize_started_event(self) -> lifetime_events.StartedEvent:
        return lifetime_events.StartedEvent(app=self._app)

    @typing_extensions.override
    def deserialize_stopping_event(self) -> lifetime_events.StoppingEvent:
        return lifetime_events.StoppingEvent(app=self._app)

    @typing_extensions.override
    def deserialize_stopped_event(self) -> lifetime_events.StoppedEvent:
        return lifetime_events.StoppedEvent(app=self._app)

    ##################
    # MESSAGE EVENTS #
    ##################

    @typing_extensions.override
    def deserialize_message_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> message_events.MessageCreateEvent:
        message = self._app.entity_factory.deserialize_message(payload)

        if message.guild_id is None:
            return message_events.DMMessageCreateEvent(app=self._app, shard=shard, message=message)

        return message_events.GuildMessageCreateEvent(app=self._app, shard=shard, message=message)

    @typing_extensions.override
    def deserialize_message_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_message: messages_models.PartialMessage | None = None,
    ) -> message_events.MessageUpdateEvent:
        message = self._app.entity_factory.deserialize_partial_message(payload)

        if message.guild_id is None:
            return message_events.DMMessageUpdateEvent(
                app=self._app, shard=shard, message=message, old_message=old_message
            )

        return message_events.GuildMessageUpdateEvent(
            app=self._app, shard=shard, message=message, old_message=old_message
        )

    @typing_extensions.override
    def deserialize_message_delete_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject,
        *,
        old_message: messages_models.Message | None = None,
    ) -> message_events.MessageDeleteEvent:
        channel_id = snowflakes.Snowflake(payload["channel_id"])
        message_id = snowflakes.Snowflake(payload["id"])

        if "guild_id" in payload:
            return message_events.GuildMessageDeleteEvent(
                app=self._app,
                shard=shard,
                channel_id=channel_id,
                message_id=message_id,
                guild_id=snowflakes.Snowflake(payload["guild_id"]),
                old_message=old_message,
            )

        return message_events.DMMessageDeleteEvent(
            app=self._app, shard=shard, channel_id=channel_id, message_id=message_id, old_message=old_message
        )

    @typing_extensions.override
    def deserialize_guild_message_delete_bulk_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject,
        *,
        old_messages: typing.Mapping[snowflakes.Snowflake, messages_models.Message] | None = None,
    ) -> message_events.GuildBulkMessageDeleteEvent:
        return message_events.GuildBulkMessageDeleteEvent(
            app=self._app,
            shard=shard,
            channel_id=snowflakes.Snowflake(payload["channel_id"]),
            guild_id=snowflakes.Snowflake(payload["guild_id"]),
            message_ids=collections.SnowflakeSet(*(snowflakes.Snowflake(message_id) for message_id in payload["ids"])),
            old_messages=old_messages or {},
        )

    ###################
    # REACTION EVENTS #
    ###################

    @typing_extensions.override
    def deserialize_message_reaction_add_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> reaction_events.ReactionAddEvent:
        reaction = structs.convert(payload, _ReactionAddPayload, self._app)
        emoji_id, emoji_name = reaction.emoji.split()
        burst_colors = [colors.Color.from_hex_code(color) for color in reaction.burst_colors]

        if reaction.member is not None:
            return reaction_events.GuildReactionAddEvent(
                app=self._app,
                shard=shard,
                member=reaction.member,
                channel_id=reaction.channel_id,
                message_id=reaction.message_id,
                emoji_id=emoji_id,
                emoji_name=emoji_name,
                is_animated=reaction.emoji.animated,
                is_burst=reaction.burst,
                burst_colors=burst_colors,
            )

        if reaction.user_id is None:
            msg = "user_id"
            raise KeyError(msg)

        return reaction_events.DMReactionAddEvent(
            app=self._app,
            shard=shard,
            channel_id=reaction.channel_id,
            message_id=reaction.message_id,
            user_id=reaction.user_id,
            emoji_id=emoji_id,
            emoji_name=emoji_name,
            is_animated=reaction.emoji.animated,
            is_burst=reaction.burst,
            burst_colors=burst_colors,
        )

    @typing_extensions.override
    def deserialize_message_reaction_remove_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> reaction_events.ReactionDeleteEvent:
        reaction = structs.load(payload, _ReactionRemovePayload)
        emoji_id, emoji_name = reaction.emoji.split()

        if reaction.guild_id is not None:
            return reaction_events.GuildReactionDeleteEvent(
                app=self._app,
                shard=shard,
                user_id=reaction.user_id,
                guild_id=reaction.guild_id,
                channel_id=reaction.channel_id,
                message_id=reaction.message_id,
                emoji_id=emoji_id,
                emoji_name=emoji_name,
                is_burst=reaction.burst,
            )

        return reaction_events.DMReactionDeleteEvent(
            app=self._app,
            shard=shard,
            user_id=reaction.user_id,
            channel_id=reaction.channel_id,
            message_id=reaction.message_id,
            emoji_id=emoji_id,
            emoji_name=emoji_name,
            is_burst=reaction.burst,
        )

    @typing_extensions.override
    def deserialize_message_reaction_remove_all_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> reaction_events.ReactionDeleteAllEvent:
        ids = structs.load(payload, _MessageIdsPayload)

        if ids.guild_id is not None:
            return reaction_events.GuildReactionDeleteAllEvent(
                app=self._app, shard=shard, guild_id=ids.guild_id, channel_id=ids.channel_id, message_id=ids.message_id
            )

        return reaction_events.DMReactionDeleteAllEvent(
            app=self._app, shard=shard, channel_id=ids.channel_id, message_id=ids.message_id
        )

    @typing_extensions.override
    def deserialize_message_reaction_remove_emoji_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> reaction_events.ReactionDeleteEmojiEvent:
        reaction = structs.load(payload, _ReactionRemoveEmojiPayload)
        emoji_id, emoji_name = reaction.emoji.split()

        if reaction.guild_id is not None:
            return reaction_events.GuildReactionDeleteEmojiEvent(
                app=self._app,
                shard=shard,
                emoji_id=emoji_id,
                emoji_name=emoji_name,
                guild_id=reaction.guild_id,
                channel_id=reaction.channel_id,
                message_id=reaction.message_id,
            )

        return reaction_events.DMReactionDeleteEmojiEvent(
            app=self._app,
            shard=shard,
            emoji_id=emoji_id,
            emoji_name=emoji_name,
            channel_id=reaction.channel_id,
            message_id=reaction.message_id,
        )

    ################
    # SHARD EVENTS #
    ################

    @typing_extensions.override
    def deserialize_shard_payload_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject, *, name: str
    ) -> shard_events.ShardPayloadEvent:
        payload = types.MappingProxyType(payload)
        return shard_events.ShardPayloadEvent(app=self._app, shard=shard, payload=payload, name=name)

    @typing_extensions.override
    def deserialize_ready_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> shard_events.ShardReadyEvent:
        return shard_events.ShardReadyEvent(
            app=self._app,
            shard=shard,
            actual_gateway_version=int(payload["v"]),
            resume_gateway_url=payload["resume_gateway_url"],
            session_id=payload["session_id"],
            my_user=self._app.entity_factory.deserialize_my_user(payload["user"]),
            unavailable_guilds=[snowflakes.Snowflake(guild["id"]) for guild in payload["guilds"]],
            application_id=snowflakes.Snowflake(payload["application"]["id"]),
            application_flags=application_models.ApplicationFlags(int(payload["application"]["flags_new"])),
        )

    @typing_extensions.override
    def deserialize_connected_event(self, shard: gateway_shard.GatewayShard) -> shard_events.ShardConnectedEvent:
        return shard_events.ShardConnectedEvent(app=self._app, shard=shard)

    @typing_extensions.override
    def deserialize_disconnected_event(self, shard: gateway_shard.GatewayShard) -> shard_events.ShardDisconnectedEvent:
        return shard_events.ShardDisconnectedEvent(app=self._app, shard=shard)

    @typing_extensions.override
    def deserialize_resumed_event(self, shard: gateway_shard.GatewayShard) -> shard_events.ShardResumedEvent:
        return shard_events.ShardResumedEvent(app=self._app, shard=shard)

    @typing_extensions.override
    def deserialize_guild_member_chunk_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> shard_events.MemberChunkEvent:
        chunk: _MemberChunkPayload[msgspec.Raw] | _MemberChunkPayload[dict[str, typing.Any]]
        if isinstance(payload, msgspec.Raw):
            # Members don't carry the guild ID, so read it first; msgspec skips the rest of the payload.
            guild_id = structs.load(payload, _GuildIdPayload).guild_id
            chunk = structs.convert(payload, _MemberChunkPayload[msgspec.Raw], self._app, guild_id=guild_id)
        else:
            guild_id = snowflakes.Snowflake(payload["guild_id"])
            chunk = structs.convert(payload, _MemberChunkPayload[dict[str, typing.Any]], self._app, guild_id=guild_id)

        presences = (
            self._app.entity_factory.deserialize_member_presence(presence, guild_id=guild_id)
            for presence in chunk.presences
        )
        return shard_events.MemberChunkEvent(
            app=self._app,
            shard=shard,
            guild_id=guild_id,
            members={member.user.id: member for member in chunk.members},
            chunk_index=chunk.chunk_index,
            chunk_count=chunk.chunk_count,
            not_found=chunk.not_found,
            presences={presence.user_id: presence for presence in presences},
            nonce=chunk.nonce,
        )

    @typing_extensions.override
    def deserialize_channel_info_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> shard_events.ChannelInfoEvent:
        channels: dict[snowflakes.Snowflake, shard_events.ChannelInfo] = {}
        for channel_payload in payload["channels"]:
            channel_id = snowflakes.Snowflake(channel_payload["id"])
            raw_start_time = channel_payload.get("voice_start_time")
            channels[channel_id] = shard_events.ChannelInfo(
                channel_id=channel_id,
                status=channel_payload.get("status"),
                voice_start_time=time.unix_epoch_to_datetime(raw_start_time, is_millis=False)
                if raw_start_time is not None
                else None,
            )

        return shard_events.ChannelInfoEvent(
            app=self._app, shard=shard, guild_id=snowflakes.Snowflake(payload["guild_id"]), channels=channels
        )

    @typing_extensions.override
    def deserialize_rate_limited_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> shard_events.ShardRateLimitedEvent:
        opcode = int(payload["opcode"])
        retry_after = float(payload["retry_after"])
        meta = payload["meta"]

        if opcode == _REQUEST_GUILD_MEMBERS_OPCODE:
            return shard_events.RequestGuildMembersRateLimitedEvent(
                app=self._app,
                shard=shard,
                opcode=opcode,
                retry_after=retry_after,
                meta=meta,
                guild_id=snowflakes.Snowflake(meta["guild_id"]),
                nonce=meta.get("nonce"),
            )

        return shard_events.ShardRateLimitedEvent(
            app=self._app, shard=shard, opcode=opcode, retry_after=retry_after, meta=meta
        )

    ###############
    # USER EVENTS #
    ###############

    @typing_extensions.override
    def deserialize_own_user_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_user: user_models.OwnUser | None = None,
    ) -> user_events.OwnUserUpdateEvent:
        return user_events.OwnUserUpdateEvent(
            app=self._app, shard=shard, user=self._app.entity_factory.deserialize_my_user(payload), old_user=old_user
        )

    ################
    # VOICE EVENTS #
    ################

    @typing_extensions.override
    def deserialize_voice_state_update_event(
        self,
        shard: gateway_shard.GatewayShard,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        old_state: voices_models.VoiceState | None = None,
    ) -> voice_events.VoiceStateUpdateEvent:
        state = self._app.entity_factory.deserialize_voice_state(payload)
        return voice_events.VoiceStateUpdateEvent(app=self._app, shard=shard, state=state, old_state=old_state)

    @typing_extensions.override
    def deserialize_voice_server_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> voice_events.VoiceServerUpdateEvent:
        server = structs.load(payload, _VoiceServerUpdatePayload)
        return voice_events.VoiceServerUpdateEvent(
            app=self._app, shard=shard, guild_id=server.guild_id, token=server.token, raw_endpoint=server.endpoint
        )

    @typing_extensions.override
    def deserialize_voice_channel_start_time_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> voice_events.VoiceChannelStartTimeUpdateEvent:
        raw_start_time = payload.get("voice_start_time")
        voice_start_time = (
            time.unix_epoch_to_datetime(raw_start_time, is_millis=False) if raw_start_time is not None else None
        )
        return voice_events.VoiceChannelStartTimeUpdateEvent(
            app=self._app,
            shard=shard,
            guild_id=snowflakes.Snowflake(payload["guild_id"]),
            channel_id=snowflakes.Snowflake(payload["id"]),
            voice_start_time=voice_start_time,
        )

    @typing_extensions.override
    def deserialize_voice_channel_status_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> voice_events.VoiceChannelStatusUpdateEvent:
        return voice_events.VoiceChannelStatusUpdateEvent(
            app=self._app,
            shard=shard,
            guild_id=snowflakes.Snowflake(payload["guild_id"]),
            channel_id=snowflakes.Snowflake(payload["id"]),
            status=payload["status"],
        )

    ################
    # MONETIZATION #
    ################

    @typing_extensions.override
    def deserialize_entitlement_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> monetization_events.EntitlementCreateEvent:
        return monetization_events.EntitlementCreateEvent(
            app=self._app, shard=shard, entitlement=self._app.entity_factory.deserialize_entitlement(payload)
        )

    @typing_extensions.override
    def deserialize_entitlement_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> monetization_events.EntitlementUpdateEvent:
        return monetization_events.EntitlementUpdateEvent(
            app=self._app, shard=shard, entitlement=self._app.entity_factory.deserialize_entitlement(payload)
        )

    @typing_extensions.override
    def deserialize_entitlement_delete_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> monetization_events.EntitlementDeleteEvent:
        return monetization_events.EntitlementDeleteEvent(
            app=self._app, shard=shard, entitlement=self._app.entity_factory.deserialize_entitlement(payload)
        )

    #########################
    # STAGE INSTANCE EVENTS #
    #########################

    @typing_extensions.override
    def deserialize_stage_instance_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> stage_events.StageInstanceCreateEvent:
        return stage_events.StageInstanceCreateEvent(
            app=self._app, shard=shard, stage_instance=self._app.entity_factory.deserialize_stage_instance(payload)
        )

    @typing_extensions.override
    def deserialize_stage_instance_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> stage_events.StageInstanceUpdateEvent:
        return stage_events.StageInstanceUpdateEvent(
            app=self._app, shard=shard, stage_instance=self._app.entity_factory.deserialize_stage_instance(payload)
        )

    @typing_extensions.override
    def deserialize_stage_instance_delete_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> stage_events.StageInstanceDeleteEvent:
        return stage_events.StageInstanceDeleteEvent(
            app=self._app, shard=shard, stage_instance=self._app.entity_factory.deserialize_stage_instance(payload)
        )

    ################
    #  POLL EVENTS #
    ################

    @typing_extensions.override
    def deserialize_poll_vote_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> poll_events.PollVoteCreateEvent:
        vote = structs.load(payload, _PollVotePayload)
        return poll_events.PollVoteCreateEvent(
            app=self._app,
            shard=shard,
            user_id=vote.user_id,
            channel_id=vote.channel_id,
            message_id=vote.message_id,
            guild_id=vote.guild_id,
            answer_id=vote.answer_id,
        )

    @typing_extensions.override
    def deserialize_poll_vote_delete_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> poll_events.PollVoteDeleteEvent:
        vote = structs.load(payload, _PollVotePayload)
        return poll_events.PollVoteDeleteEvent(
            app=self._app,
            shard=shard,
            user_id=vote.user_id,
            channel_id=vote.channel_id,
            message_id=vote.message_id,
            guild_id=vote.guild_id,
            answer_id=vote.answer_id,
        )

    @typing_extensions.override
    def deserialize_auto_mod_rule_create_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> auto_mod_events.AutoModRuleCreateEvent:
        return auto_mod_events.AutoModRuleCreateEvent(
            app=self._app, shard=shard, rule=self._app.entity_factory.deserialize_auto_mod_rule(payload)
        )

    @typing_extensions.override
    def deserialize_auto_mod_rule_update_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> auto_mod_events.AutoModRuleUpdateEvent:
        return auto_mod_events.AutoModRuleUpdateEvent(
            app=self._app, shard=shard, rule=self._app.entity_factory.deserialize_auto_mod_rule(payload)
        )

    @typing_extensions.override
    def deserialize_auto_mod_rule_delete_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> auto_mod_events.AutoModRuleDeleteEvent:
        return auto_mod_events.AutoModRuleDeleteEvent(
            app=self._app, shard=shard, rule=self._app.entity_factory.deserialize_auto_mod_rule(payload)
        )

    @typing_extensions.override
    def deserialize_auto_mod_action_execution_event(
        self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject
    ) -> auto_mod_events.AutoModActionExecutionEvent:
        channel_id = payload.get("channel_id")
        message_id = payload.get("message_id")
        alert_message_id = payload.get("alert_system_message_id")
        return auto_mod_events.AutoModActionExecutionEvent(
            app=self._app,
            shard=shard,
            guild_id=snowflakes.Snowflake(payload["guild_id"]),
            action=self._app.entity_factory.deserialize_auto_mod_action(payload["action"]),
            rule_id=snowflakes.Snowflake(payload["rule_id"]),
            rule_trigger_type=auto_mod_models.AutoModTriggerType(payload["rule_trigger_type"]),
            user_id=snowflakes.Snowflake(payload["user_id"]),
            channel_id=snowflakes.Snowflake(channel_id) if channel_id else None,
            message_id=snowflakes.Snowflake(message_id) if message_id else None,
            alert_system_message_id=snowflakes.Snowflake(alert_message_id) if alert_message_id is not None else None,
            content=payload.get("content") or None,
            matched_keyword=payload["matched_keyword"],
            matched_content=payload.get("matched_content") or None,
        )
