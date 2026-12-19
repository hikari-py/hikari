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
"""Check hikari's models against Discord's OpenAPI spec.

Usage: python scripts/spec_check.py path/to/openapi_preview.json

Fails when a model is stricter than the spec (requires an optional key, rejects a nullable one) or a field's
type family doesn't match. Reports spec fields and enum values the models don't have yet.
"""

from __future__ import annotations

import collections.abc
import datetime
import json
import pathlib
import sys
import types
import typing

import msgspec

from hikari import applications
from hikari import audit_logs
from hikari import auto_mod
from hikari import channels
from hikari import commands
from hikari import components
from hikari import embeds
from hikari import emojis
from hikari import guilds
from hikari import invites
from hikari import messages
from hikari import monetization
from hikari import permissions
from hikari import polls
from hikari import scheduled_events
from hikari import sessions
from hikari import snowflakes
from hikari import stage_instances
from hikari import stickers
from hikari import templates
from hikari import users
from hikari import voices
from hikari import webhooks
from hikari.internal import enums
from hikari.internal import structs

_GUILD_CHANNEL = ["GuildChannelResponse"]
_THREAD = ["ThreadResponse"]
_INTEGRATIONS = [
    "DiscordIntegrationResponse",
    "ExternalConnectionIntegrationResponse",
    "GuildSubscriptionIntegrationResponse",
]

MODELS: dict[type, list[str]] = {
    users.UserImpl: ["UserResponse"],
    users.OwnUser: ["UserPIIResponse"],
    users.AvatarDecoration: ["UserAvatarDecorationResponse"],
    users.PrimaryGuild: ["UserPrimaryGuildResponse"],
    guilds.Member: ["GuildMemberResponse", "PrivateGuildMemberResponse"],
    # InteractionMember: left out, incoming interactions aren't HTTP responses so the spec has no schema for them
    # GuildChannelResponse is one schema for every non-thread guild channel type
    channels.GuildCategory: _GUILD_CHANNEL,
    channels.GuildTextChannel: _GUILD_CHANNEL,
    channels.GuildNewsChannel: _GUILD_CHANNEL,
    channels.GuildVoiceChannel: _GUILD_CHANNEL,
    channels.GuildStageChannel: _GUILD_CHANNEL,
    channels.GuildForumChannel: _GUILD_CHANNEL,
    channels.GuildMediaChannel: _GUILD_CHANNEL,
    channels.GuildNewsThread: _THREAD,
    channels.GuildPublicThread: _THREAD,
    channels.GuildPrivateThread: _THREAD,
    channels.DMChannel: ["PrivateChannelResponse"],
    channels.GroupDMChannel: ["PrivateGroupChannelResponse"],
    channels.ThreadMember: ["ThreadMemberResponse"],
    channels.ThreadMetadata: ["ThreadMetadataResponse"],
    channels.PermissionOverwrite: ["ChannelPermissionOverwriteResponse"],
    channels.ForumTag: ["ForumTagResponse"],
    channels.ChannelFollow: ["ChannelFollowerResponse"],
    emojis.KnownCustomEmoji: ["EmojiResponse"],
    stickers.GuildSticker: ["GuildStickerResponse"],
    stickers.StandardSticker: ["StandardStickerResponse"],
    stickers.StickerPack: ["StickerPackResponse"],
    polls.Poll: ["PollResponse"],
    polls.PollAnswer: ["PollAnswerResponse"],
    polls.PollMedia: ["PollMediaResponse"],
    polls.PollResult: ["PollResultsResponse"],
    polls.PollAnswerCount: ["PollResultsEntryResponse"],
    voices.VoiceState: ["VoiceStateResponse"],
    voices.VoiceRegion: ["VoiceRegionResponse"],
    stage_instances.StageInstance: ["StageInstanceResponse"],
    sessions.GatewayBotInfo: ["GatewayBotResponse"],
    sessions.SessionStartLimit: ["GatewayBotSessionStartLimitResponse"],
    monetization.Entitlement: ["EntitlementResponse"],
    # monetization.SKU: left out, the spec has no SKU schema
    embeds.Embed: ["MessageEmbedResponse"],
    embeds.EmbedField: ["MessageEmbedFieldResponse"],
    embeds.EmbedFooter: ["MessageEmbedFooterResponse"],
    embeds.EmbedImage: ["MessageEmbedImageResponse"],
    embeds.EmbedVideo: ["MessageEmbedVideoResponse"],
    embeds.EmbedProvider: ["MessageEmbedProviderResponse"],
    embeds.EmbedAuthor: ["MessageEmbedAuthorResponse"],
    templates.Template: ["GuildTemplateResponse"],
    templates.TemplateGuild: ["GuildTemplateSnapshotResponse"],
    templates.TemplateRole: ["GuildTemplateRoleResponse"],
    webhooks.IncomingWebhook: ["GuildIncomingWebhookResponse"],
    webhooks.ApplicationWebhook: ["ApplicationIncomingWebhookResponse"],
    webhooks.ChannelFollowerWebhook: ["ChannelFollowerWebhookResponse"],
    scheduled_events.ScheduledStageEvent: ["StageScheduledEventResponse"],
    scheduled_events.ScheduledVoiceEvent: ["VoiceScheduledEventResponse"],
    scheduled_events.ScheduledExternalEvent: ["ExternalScheduledEventResponse"],
    scheduled_events.ScheduledEventUser: ["ScheduledEventUserResponse"],
    scheduled_events.ScheduledEventRecurrenceRule: ["RecurrenceRuleResponse"],
    scheduled_events.ScheduledEventRecurrenceNWeekday: ["ByNWeekdayResponse"],
    auto_mod.AutoModRule: ["KeywordRuleResponse"],
    # Actions and triggers are decoded from the action's/rule's metadata object
    auto_mod.AutoModBlockMessage: ["BlockMessageActionMetadataResponse"],
    auto_mod.AutoModSendAlertMessage: ["FlagToChannelActionMetadataResponse"],
    auto_mod.AutoModTimeout: ["UserCommunicationDisabledActionMetadataResponse"],
    auto_mod.KeywordTrigger: ["KeywordTriggerMetadataResponse"],
    auto_mod.KeywordPresetTrigger: ["DefaultKeywordListTriggerMetadataResponse"],
    auto_mod.MentionSpamTrigger: ["MentionSpamTriggerMetadataResponse"],
    auto_mod.MemberProfileTrigger: ["KeywordTriggerMetadataResponse"],
    commands.SlashCommand: ["ApplicationCommandResponse"],
    commands.ContextMenuCommand: ["ApplicationCommandResponse"],
    commands.CommandOption: [
        "ApplicationCommandStringOptionResponse",
        "ApplicationCommandIntegerOptionResponse",
        "ApplicationCommandChannelOptionResponse",
        "ApplicationCommandSubcommandOptionResponse",
    ],
    commands.CommandChoice: [
        "ApplicationCommandOptionStringChoiceResponse",
        "ApplicationCommandOptionIntegerChoiceResponse",
        "ApplicationCommandOptionNumberChoiceResponse",
    ],
    commands.GuildCommandPermissions: ["CommandPermissionsResponse"],
    commands.CommandPermission: ["CommandPermissionResponse"],
    components.ActionRowComponent: ["ActionRowComponentResponse"],
    components.ButtonComponent: ["ButtonComponentResponse"],
    components.SelectMenuComponent: [
        "UserSelectComponentResponse",
        "RoleSelectComponentResponse",
        "MentionableSelectComponentResponse",
    ],
    components.TextSelectMenuComponent: ["StringSelectComponentResponse"],
    components.SelectMenuOption: ["StringSelectOptionResponse"],
    components.ChannelSelectMenuComponent: ["ChannelSelectComponentResponse"],
    components.TextInputComponent: ["TextInputComponentResponse"],
    components.SectionComponent: ["SectionComponentResponse"],
    components.ThumbnailComponent: ["ThumbnailComponentResponse"],
    components.TextDisplayComponent: ["TextDisplayComponentResponse"],
    components.MediaGalleryComponent: ["MediaGalleryComponentResponse"],
    components.MediaGalleryItem: ["MediaGalleryItemResponse"],
    components.SeparatorComponent: ["SeparatorComponentResponse"],
    components.FileComponent: ["FileComponentResponse"],
    components.ContainerComponent: ["ContainerComponentResponse"],
    components.MediaResource: ["UnfurledMediaResponse"],
    guilds.GuildWidget: ["WidgetSettingsResponse"],
    guilds.GuildIncidents: ["GuildIncidentsDataResponse"],
    guilds.Role: ["GuildRoleResponse"],
    guilds.IntegrationAccount: ["AccountResponse"],
    guilds.IntegrationApplication: ["IntegrationApplicationResponse"],
    guilds.PartialIntegration: [
        "PartialDiscordIntegrationResponse",
        "PartialExternalConnectionIntegrationResponse",
        "PartialGuildSubscriptionIntegrationResponse",
    ],
    guilds.Integration: _INTEGRATIONS,
    guilds.WelcomeChannel: ["GuildWelcomeScreenChannelResponse"],
    guilds.WelcomeScreen: ["GuildWelcomeScreenResponse"],
    guilds.GuildOnboarding: ["UserGuildOnboardingResponse", "GuildOnboardingResponse"],
    guilds.GuildOnboardingPrompt: ["OnboardingPromptResponse"],
    guilds.GuildOnboardingPromptOption: ["OnboardingPromptOptionResponse"],
    guilds.GuildBan: ["GuildBanResponse"],
    guilds.BulkBanResponse: ["BulkBanUsersResponse"],
    guilds.GuildPreview: ["GuildPreviewResponse"],
    guilds.RESTGuild: ["GuildWithCountsResponse", "GuildResponse"],
    # GatewayGuild: left out, the spec has no gateway payloads
    applications.OwnConnection: ["ConnectedAccountResponse"],
    applications.OwnGuild: ["MyGuildResponse"],
    applications.OwnApplicationRoleConnection: ["ApplicationUserRoleConnectionResponse"],
    applications.TeamMember: ["TeamMemberResponse"],
    applications.Team: ["TeamResponse"],
    applications.InviteApplication: ["InviteApplicationResponse"],
    applications.ActivityInstance: ["EmbeddedActivityInstance"],
    applications.ActivityLocation: ["GuildChannelLocation", "PrivateChannelLocation"],
    applications.ApplicationInstallParameters: ["ApplicationOAuth2InstallParamsResponse"],
    applications.OAuth2InstallParameters: ["ApplicationOAuth2InstallParamsResponse"],
    applications.ApplicationIntegrationConfiguration: ["ApplicationIntegrationTypeConfigurationResponse"],
    applications.Application: ["PrivateApplicationResponse"],
    applications.AuthorizationApplication: ["ApplicationResponse"],
    applications.AuthorizationInformation: ["OAuth2GetAuthorizationResponse"],
    # OAuth2 tokens: left out, the spec has no schema for the token endpoint's responses
    applications.ApplicationRoleConnectionMetadataRecord: ["ApplicationRoleConnectionsMetadataItemResponse"],
    invites.VanityURL: ["VanityURLResponse"],
    invites.InviteGuild: ["InviteGuildResponse"],
    invites.InviteRole: ["InviteGuildRoleResponse"],
    invites.Invite: ["GuildInviteResponse", "GroupDMInviteResponse", "FriendInviteResponse"],
    # Only guild invites are listed or created with metadata
    invites.InviteWithMetadata: ["GuildInviteResponse"],
    messages.Attachment: ["MessageAttachmentResponse"],
    messages.ReactionCountDetails: ["MessageReactionCountDetailsResponse"],
    messages.Reaction: ["MessageReactionResponse"],
    messages.MessageActivity: ["MessageActivityResponse"],
    messages.MessageReference: ["MessageReferenceResponse"],
    messages.MessageApplication: ["BasicApplicationResponseWithBot"],
    # The factory decodes snapshots from their inner message object
    messages.MessageSnapshot: ["MinimalContentMessageResponse"],
    messages.PinnedMessage: ["PinnedMessageResponse"],
    messages.Message: ["MessageResponse"],
    # PartialMessage: left out, only MESSAGE_UPDATE sends partial messages and the spec has no gateway payloads
    messages.MessageSearchResult: ["GuildSearchResponse"],
    audit_logs.AuditLog: ["GuildAuditLogResponse"],
    audit_logs.AuditLogEntry: ["AuditLogEntryResponse"],
    audit_logs.AuditLogChange: ["AuditLogObjectChangeResponse"],
    # Entry infos: left out, the spec types options as a map of strings
}

_MASTER_RAISED = "master raised too; Discord always sends it"
_CHANNEL_TYPE_FIELD = "the schema covers every channel type; master raised too, Discord sends it for this one"
_TYPE_FROM_PARENT = "the factory adds the type from the parent object"
_NULL_LOCALIZATIONS = "the factory turns null into {}, like master"
_MEDIA_BY_HAND = "built by hand; absent keys become UNDEFINED, like master"
_GUILD_ID_ARGUMENT = "filled from the guild_id argument; master raised too without it"
_SNOWFLAKE_STRING = "master parsed it as a snowflake too"
_BY_HAND = "built by hand with master's code, so it behaves like master"
_METADATA = "the schema covers invites without metadata; master raised too, Discord sends it with metadata"
_GUILD_CHANNELS = (
    channels.GuildCategory,
    channels.GuildTextChannel,
    channels.GuildNewsChannel,
    channels.GuildVoiceChannel,
    channels.GuildStageChannel,
    channels.GuildForumChannel,
    channels.GuildMediaChannel,
)
_COMMANDS = (commands.SlashCommand, commands.ContextMenuCommand)

ALLOWLIST: dict[tuple[type, str], str] = {
    (users.AvatarDecoration, "sku_id"): _MASTER_RAISED,
    **{(model, "permission_overwrites"): _CHANNEL_TYPE_FIELD for model in _GUILD_CHANNELS},
    **{
        (model, "topic"): _CHANNEL_TYPE_FIELD
        for model in (
            channels.GuildTextChannel,
            channels.GuildNewsChannel,
            channels.GuildForumChannel,
            channels.GuildMediaChannel,
        )
    },
    **{(model, "bitrate"): _CHANNEL_TYPE_FIELD for model in (channels.GuildVoiceChannel, channels.GuildStageChannel)},
    **{
        (model, "user_limit"): _CHANNEL_TYPE_FIELD for model in (channels.GuildVoiceChannel, channels.GuildStageChannel)
    },
    (channels.GuildStageChannel, "rtc_region"): _CHANNEL_TYPE_FIELD,
    **{
        (model, "default_sort_order"): "the factory turns null into 0, like master"
        for model in (channels.GuildForumChannel, channels.GuildMediaChannel)
    },
    **{
        (model, "parent_id"): "master asserted it was set; threads always have a parent"
        for model in (channels.GuildNewsThread, channels.GuildPublicThread, channels.GuildPrivateThread)
    },
    (channels.DMChannel, "recipient"): "the factory fills it from recipients[0]",
    (channels.ThreadMetadata, "archive_timestamp"): _MASTER_RAISED,
    (voices.VoiceState, "guild_id"): "the factory fills it from the guild_id argument or raises, like master",
    (voices.VoiceState, "self_stream"): "the factory turns null into False",
    (embeds.Embed, "flags"): _MASTER_RAISED,
    (embeds.EmbedImage, "url"): "the factory drops media without a URL, like master",
    (embeds.EmbedVideo, "url"): "the factory drops media without a URL, like master",
    (templates.Template, "creator"): _MASTER_RAISED,
    (templates.Template, "is_dirty"): "the factory coerces it with bool(), like master",
    (templates.TemplateGuild, "id"): "the factory fills it from the template's source_guild_id",
    (templates.TemplateGuild, "icon_hash"): _MASTER_RAISED,
    (webhooks.IncomingWebhook, "channel_id"): _MASTER_RAISED,
    (webhooks.IncomingWebhook, "guild_id"): _MASTER_RAISED,
    (webhooks.ChannelFollowerWebhook, "channel_id"): _MASTER_RAISED,
    (webhooks.ChannelFollowerWebhook, "guild_id"): _MASTER_RAISED,
    (webhooks.ApplicationWebhook, "application_id"): _MASTER_RAISED,
    (scheduled_events.ScheduledStageEvent, "channel_id"): _MASTER_RAISED,
    (scheduled_events.ScheduledVoiceEvent, "channel_id"): _MASTER_RAISED,
    (scheduled_events.ScheduledExternalEvent, "scheduled_end_time"): _MASTER_RAISED,
    (
        scheduled_events.ScheduledExternalEvent,
        "location",
    ): "the factory takes it from entity_metadata; master raised too",
    (scheduled_events.ScheduledEventUser, "user"): "the factory decodes it first; master raised too",
    (auto_mod.AutoModRule, "trigger"): "built by hand from trigger_type and trigger_metadata",
    **{
        (model, "type"): _TYPE_FROM_PARENT
        for model in (
            auto_mod.AutoModBlockMessage,
            auto_mod.AutoModSendAlertMessage,
            auto_mod.AutoModTimeout,
            auto_mod.KeywordTrigger,
            auto_mod.KeywordPresetTrigger,
            auto_mod.MentionSpamTrigger,
            auto_mod.MemberProfileTrigger,
        )
    },
    **{(model, "default_member_permissions"): "the factory turns null into 0, like master" for model in _COMMANDS},
    **{(model, "guild_id"): _GUILD_ID_ARGUMENT for model in _COMMANDS},
    **{(model, "contexts"): "the factory turns null into [], like master" for model in _COMMANDS},
    **{(model, "name_localizations"): _NULL_LOCALIZATIONS for model in (*_COMMANDS, commands.CommandOption)},
    (commands.SlashCommand, "description_localizations"): _NULL_LOCALIZATIONS,
    (commands.CommandOption, "description_localizations"): _NULL_LOCALIZATIONS,
    (commands.CommandChoice, "name_localizations"): _NULL_LOCALIZATIONS,
    (commands.GuildCommandPermissions, "command_id"): "the factory fills it from id",
    (components.TextInputComponent, "value"): "master raised too; Discord sends it in modal submits",
    (components.MediaResource, "resource"): "built by hand from url",
    **{
        (components.MediaResource, name): _MEDIA_BY_HAND
        for name in ("width", "height", "content_type", "loading_state")
    },
    (guilds.Integration, "guild_id"): _GUILD_ID_ARGUMENT,
    (guilds.Integration, "id"): _SNOWFLAKE_STRING,
    (guilds.RESTGuild, "incidents_data"): "the factory turns null into no incidents, like master",
    (applications.OwnConnection, "name"): _BY_HAND,
    (applications.OwnGuild, "approximate_member_count"): "master raised too; hikari always asks for counts",
    (applications.OwnGuild, "approximate_presence_count"): "master raised too; hikari always asks for counts",
    (applications.ActivityInstance, "launch_id"): _SNOWFLAKE_STRING,
    (applications.Application, "bot_public"): _MASTER_RAISED,
    (applications.Application, "bot_require_code_grant"): _MASTER_RAISED,
    (applications.Application, "flags_new"): "ApplicationFlags parses the string, like master's int()",
    (applications.ApplicationRoleConnectionMetadataRecord, "name_localizations"): _NULL_LOCALIZATIONS,
    (applications.ApplicationRoleConnectionMetadataRecord, "description_localizations"): _NULL_LOCALIZATIONS,
    (invites.VanityURL, "code"): _BY_HAND,
    **{
        (model, "roles"): "the factory turns null into [], like master"
        for model in (invites.Invite, invites.InviteWithMetadata)
    },
    **{
        (invites.InviteWithMetadata, name): _METADATA
        for name in ("uses", "max_uses", "max_age", "temporary", "created_at")
    },
    (messages.Reaction, "is_me"): "built by hand from me; master raised too",
    (messages.Reaction, "burst_colors"): _BY_HAND,
    (messages.MessageSearchResult, "threads"): _BY_HAND,
    (messages.MessageSearchResult, "members"): _BY_HAND,
    (audit_logs.AuditLog, "auto_mod_rules"): "built by hand from auto_moderation_rules, like master",
    (audit_logs.AuditLog, "entries"): "built by hand from audit_log_entries, like master",
    (audit_logs.AuditLogEntry, "guild_id"): _GUILD_ID_ARGUMENT,
    **{(audit_logs.AuditLogChange, name): _BY_HAND for name in ("new_value", "old_value", "key")},
}
"""(model, Discord field name) to the reason its findings are ignored."""

FAIL_KINDS = frozenset(("stricter", "type"))
_CHECKED_FAMILIES = frozenset(("snowflake", "permissions", "date-time", "str", "int", "bool"))
_SPEC_TYPE_FAMILIES = {
    "string": "str",
    "integer": "int",
    "boolean": "bool",
    "number": "float",
    "array": "array",
    "object": "object",
}
_MODEL_TYPE_FAMILIES = (
    # Order matters: subclasses before their bases
    (snowflakes.Snowflake, "snowflake"),
    (permissions.Permissions, "permissions"),
    (datetime.datetime, "date-time"),
    (bool, "bool"),
    (int, "int"),
    (str, "str"),
    (float, "float"),
    (msgspec.Struct, "object"),
)
_NULL = {"type": "null"}
_DECODES_FROM = frozenset((("snowflake", "int"), ("permissions", "str"), ("permissions", "int")))
"""(model family, spec family) pairs that `structs.dec_hook` converts."""


class Finding(typing.NamedTuple):
    schema: str
    field: str
    kind: str
    message: str

    @property
    def failed(self) -> bool:
        return self.kind in FAIL_KINDS


def _resolve(schema: dict[str, typing.Any], spec: dict[str, typing.Any]) -> dict[str, typing.Any]:
    while "$ref" in schema:
        schema = spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    return schema


def _split_null(schema: dict[str, typing.Any], spec: dict[str, typing.Any]) -> tuple[dict[str, typing.Any], bool]:
    schema = _resolve(schema, spec)
    type_ = schema.get("type")
    if isinstance(type_, list) and "null" in type_:
        rest = [t for t in type_ if t != "null"]
        return {**schema, "type": rest[0] if len(rest) == 1 else rest}, True

    options = schema.get("oneOf", [])
    if _NULL in options:
        rest = [o for o in options if o != _NULL]
        return (_resolve(rest[0], spec) if len(rest) == 1 else {"oneOf": rest}), True

    return schema, False


def _split_none(tp: object) -> tuple[object, bool]:
    if not isinstance(tp, types.UnionType) and typing.get_origin(tp) is not typing.Union:
        return tp, False

    args = typing.get_args(tp)
    rest = [a for a in args if a not in {types.NoneType, msgspec.UnsetType}]
    return (rest[0] if len(rest) == 1 else None), types.NoneType in args


def _spec_family(schema: dict[str, typing.Any]) -> str | None:
    if (fmt := schema.get("format")) in {"snowflake", "date-time"}:
        return fmt
    type_ = schema.get("type")
    return _SPEC_TYPE_FAMILIES.get(type_) if isinstance(type_, str) else None


def _model_family(tp: object) -> str | None:
    origin = typing.get_origin(tp) or tp
    if not isinstance(origin, type):
        return None
    if issubclass(origin, collections.abc.Sequence) and not issubclass(origin, str):
        return "array"
    return next((family for cls, family in _MODEL_TYPE_FAMILIES if issubclass(origin, cls)), None)


def _check_type(tp: object, schema: dict[str, typing.Any], spec: dict[str, typing.Any]) -> tuple[str, str] | None:
    model_family, spec_family = _model_family(tp), _spec_family(schema)
    if model_family == spec_family == "array":
        return _check_type(typing.get_args(tp)[0], _split_null(schema.get("items", {}), spec)[0], spec)
    if model_family is not None and (model_family == spec_family or (model_family, spec_family) in _DECODES_FROM):
        return None

    message = f"spec is {spec_family or '?'}, model is {getattr(tp, '__name__', tp)}"
    if model_family in _CHECKED_FAMILIES and spec_family in _CHECKED_FAMILIES:
        return "type", message
    return "unchecked", message


def check_model(model: type, schemas: list[str], spec: dict[str, typing.Any]) -> list[Finding]:
    """Compare `model`'s fields with each of the named schemas in `spec`."""
    fields = {f.encode_name: f for f in msgspec.structs.fields(model) if f.encode_name != structs.APP_FIELD.name}
    findings: list[Finding] = []

    for schema_name in schemas:
        schema = spec["components"]["schemas"][schema_name]
        properties: dict[str, typing.Any] = schema.get("properties", {})
        required = set(schema.get("required", ()))

        for name, field in fields.items():
            if field.required and name not in required:
                findings.append(Finding(schema_name, name, "stricter", "required by the model, optional in the spec"))
            if name not in properties:
                continue

            prop, nullable = _split_null(properties[name], spec)
            tp, accepts_none = _split_none(field.type)
            if nullable and not accepts_none:
                findings.append(Finding(schema_name, name, "stricter", "nullable in the spec, model rejects None"))
            if problem := _check_type(tp, prop, spec):
                findings.append(Finding(schema_name, name, *problem))
            if isinstance(tp, type) and issubclass(tp, enums.Enum):
                values = {o["const"] for o in prop.get("oneOf", ()) if "const" in o}
                if missing := sorted(values - {member.value for member in tp}, key=str):
                    findings.append(Finding(schema_name, name, "enum", f"{tp.__name__} lacks {missing}"))

        findings.extend(
            Finding(schema_name, name, "missing", "in the spec, not on the model")
            for name in sorted(properties.keys() - fields.keys())
        )

    return [f for f in findings if (model, f.field) not in ALLOWLIST]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2

    spec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    failed = False
    for model, schemas in MODELS.items():
        findings = check_model(model, schemas, spec)
        model_failed = any(f.failed for f in findings)
        print(f"{model.__module__}.{model.__qualname__} ({', '.join(schemas)}): {'FAIL' if model_failed else 'OK'}")
        for finding in findings:
            level = "FAIL" if finding.failed else "note"
            print(f"  {level} {finding.kind:<9} [{finding.schema}] {finding.field}: {finding.message}")
        failed |= model_failed

    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
