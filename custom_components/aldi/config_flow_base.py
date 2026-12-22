# mypy: disable-error-code="attr-defined,unused-ignore,arg-type,return-value,no-redef"
"""Reusable Home Assistant ConfigFlow & OptionsFlow base patterns.

Includes smart threshold progress dialogs, parallel discovery & lookup caching,
dynamic package-scoped external API start screens, auto-mode Privacy onboarding,
and modern BaseOptionsFlow with collapsible sections & categorized menus.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
from collections.abc import Callable, Coroutine
from pathlib import Path
from typing import Any

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol
try:
    from homeassistant import config_entries
    from homeassistant.helpers.selector import (
        BooleanSelector,
        NumberSelector,
        NumberSelectorConfig,
        NumberSelectorMode,
    )
except ImportError:  # Standalone / test environments without Home Assistant installed

    class _FallbackConfigFlow:
        def __init_subclass__(cls, **kwargs: Any) -> None:
            pass

    class _FallbackOptionsFlow:
        config_entry: Any = None

    class _FallbackConfigEntries:
        ConfigFlow = _FallbackConfigFlow
        OptionsFlow = _FallbackOptionsFlow
        OptionsFlowWithReload = _FallbackOptionsFlow
        ConfigFlowResult = dict
        SOURCE_IMPORT = "import"

    class _FallbackSelector:
        def __init__(self, config: Any = None) -> None:
            self.config = config

        def __call__(self, value: Any) -> Any:
            return value

    class _FallbackNumberSelectorMode:
        BOX = "box"

    config_entries = _FallbackConfigEntries()  # type: ignore[assignment,misc]
    BooleanSelector = _FallbackSelector  # type: ignore[assignment,misc]
    NumberSelector = _FallbackSelector  # type: ignore[assignment,misc]
    NumberSelectorConfig = dict  # type: ignore[assignment,misc]
    NumberSelectorMode = _FallbackNumberSelectorMode  # type: ignore[assignment,misc]

if __package__:
    from . import config_flow_helpers as _cf_helpers
else:
    import importlib.util as _importlib_util
    import sys as _sys

    _helpers_path = Path(__file__).with_name("config_flow_helpers.py")
    _helpers_spec = _importlib_util.spec_from_file_location(
        "config_flow_helpers", _helpers_path
    )
    if _helpers_spec is None or _helpers_spec.loader is None:
        raise ImportError(f"Could not load {_helpers_path}")
    _cf_helpers = _importlib_util.module_from_spec(_helpers_spec)
    _sys.modules["config_flow_helpers"] = _cf_helpers
    _helpers_spec.loader.exec_module(_cf_helpers)

CONF_PRIVACY_ACCEPTED = _cf_helpers.CONF_PRIVACY_ACCEPTED
PRIVACY_TRANSLATIONS = _cf_helpers.PRIVACY_TRANSLATIONS
STANDARD_FLOW_TRANSLATIONS = _cf_helpers.STANDARD_FLOW_TRANSLATIONS
_extract_destinations = _cf_helpers._extract_destinations
_extract_frequency = _cf_helpers._extract_frequency
_extract_host = _cf_helpers._extract_host
_extract_storage = _cf_helpers._extract_storage
_format_interval = _cf_helpers._format_interval
_read_manifest = _cf_helpers._read_manifest
async_cached_lookup = _cf_helpers.async_cached_lookup
async_discover_local_service = _cf_helpers.async_discover_local_service
async_ensure_application_credentials = _cf_helpers.async_ensure_application_credentials
async_get_lan_gateways = _cf_helpers.async_get_lan_gateways
build_boolean_selector = _cf_helpers.build_boolean_selector
build_number_selector = _cf_helpers.build_number_selector
build_panel_deep_link = _cf_helpers.build_panel_deep_link
build_password_selector = _cf_helpers.build_password_selector
build_privacy_summary = _cf_helpers.build_privacy_summary
build_section = _cf_helpers.build_section
build_select_selector = _cf_helpers.build_select_selector
build_start_screen_summary = _cf_helpers.build_start_screen_summary
build_text_selector = _cf_helpers.build_text_selector
build_url_selector = _cf_helpers.build_url_selector
discover_companion_entries = _cf_helpers.discover_companion_entries
format_external_apis = _cf_helpers.format_external_apis
introspect_integration_package = _cf_helpers.introspect_integration_package
is_hassio_environment = _cf_helpers.is_hassio_environment
map_connection_error = _cf_helpers.map_connection_error
normalize_hassio_discovery = _cf_helpers.normalize_hassio_discovery
parse_url_input = _cf_helpers.parse_url_input
probe_candidate_hosts = _cf_helpers.probe_candidate_hosts
probe_candidate_urls = _cf_helpers.probe_candidate_urls
read_local_api_token = _cf_helpers.read_local_api_token

_LOGGER = logging.getLogger(__name__)

# The step a finished task goes on to, called without arguments once the flow
# is back in charge. Bind arguments with functools.partial or a lambda.
type NextStep = Callable[[], Any]

_OPTIONS_FLOW_BASE = getattr(
    config_entries, "OptionsFlowWithReload", config_entries.OptionsFlow
)


async def _finish(task: asyncio.Task[NextStep]) -> NextStep:
    """Wait for task without letting a cancellation reach it."""
    return await asyncio.shield(task)


async def _invoke_next_step(next_step: NextStep) -> Any:
    """Execute a NextStep callable (sync or async)."""
    result = next_step()
    if inspect.isawaitable(result):
        result = await result
    return result


class ProgressFlowMixin:
    """Run slow flow steps in the background with a fast-path threshold to avoid flicker."""

    _progress_task: asyncio.Task[NextStep] | None = None
    _progress_on_error: Callable[[Exception], Any] | None = None

    async def async_run_progress(
        self,
        step_id: str,
        work: Callable[[], Coroutine[Any, Any, NextStep]],
        *,
        shield: bool = False,
        fast_timeout: float = 0.4,
        task_name: str | None = None,
        description_placeholders: dict[str, str] | None = None,
        on_error: Callable[[Exception], Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Start work; finish instantly if under fast_timeout, else show HA progress dialog."""
        if self._progress_task is None:
            name = task_name or f"{getattr(self, 'handler', 'integration')} {step_id}"
            self._progress_on_error = on_error

            async def _runner() -> NextStep:
                if shield:
                    inner = asyncio.create_task(work())
                    return await asyncio.shield(inner)
                return await work()

            self._progress_task = self.hass.async_create_task(_runner(), name)

            if fast_timeout > 0:
                try:
                    next_step = await asyncio.wait_for(
                        asyncio.shield(self._progress_task),
                        timeout=fast_timeout,
                    )
                except TimeoutError:
                    pass
                except Exception as exc:  # noqa: BLE001
                    self._progress_task = None
                    handler = self._progress_on_error
                    self._progress_on_error = None
                    if handler is not None:
                        res = handler(exc)
                        return await res if inspect.isawaitable(res) else res
                    _LOGGER.exception("The %s step failed", name)
                    return self.async_abort(reason="unknown")
                else:
                    self._progress_task = None
                    self._progress_on_error = None
                    return await _invoke_next_step(next_step)

        if not self._progress_task.done():
            kwargs: dict[str, Any] = {
                "step_id": step_id,
                "progress_action": step_id,
                "progress_task": self._progress_task,
            }
            if description_placeholders is not None:
                kwargs["description_placeholders"] = description_placeholders
            return self.async_show_progress(**kwargs)
        return self.async_show_progress_done(next_step_id="progress_done")

    async def _async_progress(
        self,
        step_id: str,
        work: Callable[[], Coroutine[Any, Any, NextStep]],
        *,
        shield: bool = False,
        fast_timeout: float = 0.0,
        description_placeholders: dict[str, str] | None = None,
        on_error: Callable[[Exception], Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Compatibility alias for async_run_progress (defaults to immediate progress dialog)."""
        return await self.async_run_progress(
            step_id,
            work,
            shield=shield,
            fast_timeout=fast_timeout,
            description_placeholders=description_placeholders,
            on_error=on_error,
        )

    async def async_step_progress_done(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Go on to the step the finished task picked."""
        task, self._progress_task = self._progress_task, None
        handler, self._progress_on_error = self._progress_on_error, None
        if task is None:
            return self.async_abort(reason="unknown")
        try:
            next_step = task.result()
        except Exception as exc:  # noqa: BLE001
            if handler is not None:
                res = handler(exc)
                return await res if inspect.isawaitable(res) else res
            _LOGGER.exception("The %s step failed", task.get_name())
            return self.async_abort(reason="unknown")
        return await _invoke_next_step(next_step)

    def async_show_retry_menu(
        self,
        step_id: str,
        retry_step: str,
        back_step: str,
        *,
        description_placeholders: dict[str, str] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Show a standardized Retry/Back menu instead of an empty submit form."""
        kwargs: dict[str, Any] = {
            "step_id": step_id,
            "menu_options": [retry_step, back_step],
        }
        if description_placeholders is not None:
            kwargs["description_placeholders"] = description_placeholders
        return self.async_show_menu(**kwargs)


class BaseConfigFlow(ProgressFlowMixin, config_entries.ConfigFlow):
    """Shared ConfigFlow base with dynamic start screen, smart progress, and auto privacy."""

    PRIVACY_MODE: str = "auto"  # "auto" | "required" | "banner_only" | "off"
    PRIVACY_STEP_ENABLED: bool = True
    PRIVACY_REQUIRE_ACKNOWLEDGE: bool = True

    def _package_dir(self) -> Path | None:
        """Resolve the integration's package directory for runtime introspection."""
        module = __import__(self.__class__.__module__, fromlist=["__file__"])
        mod_file = getattr(module, "__file__", None)
        return Path(mod_file).resolve().parent if mod_file else None

    def _flow_language(self) -> str:
        """Return active Home Assistant UI language ('de' or 'en')."""
        hass = getattr(self, "hass", None)
        cfg = getattr(hass, "config", None)
        lang = str(getattr(cfg, "language", "en") or "en").lower()
        return "de" if lang.startswith("de") else "en"

    def build_start_screen_placeholders(
        self,
        *,
        discovery_status: str | None = None,
        extra_hosts: list[str] | None = None,
        entry_data: dict[str, Any] | None = None,
        data_scope: str | None = None,
        scan_interval_seconds: int | None = None,
        custom_placeholders: dict[str, str] | None = None,
    ) -> dict[str, str]:
        """Build dynamic start-screen placeholders with package-scoped external API list."""
        summary = build_start_screen_summary(
            self._package_dir(),
            entry_data=entry_data,
            discovery_status=discovery_status,
            extra_hosts=extra_hosts,
            scan_interval_seconds=scan_interval_seconds,
            data_scope=data_scope,
            lang=self._flow_language(),
        )
        if custom_placeholders:
            summary.update(custom_placeholders)
        return summary

    def async_show_form(
        self,
        *,
        step_id: str | None = None,
        data_schema: Any = None,
        errors: dict[str, str] | None = None,
        description_placeholders: dict[str, str] | None = None,
        last_step: bool | None = None,
        preview: str | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Auto-inject dynamic start-screen & external API placeholders on step_id='user'."""
        merged_placeholders = description_placeholders
        if step_id == "user":
            base_ph = self.build_start_screen_placeholders()
            if description_placeholders:
                base_ph.update(description_placeholders)
            merged_placeholders = base_ph
        kwargs: dict[str, Any] = {
            "step_id": step_id,
            "data_schema": data_schema,
            "errors": errors,
            "description_placeholders": merged_placeholders,
        }
        if last_step is not None:
            kwargs["last_step"] = last_step
        if preview is not None:
            kwargs["preview"] = preview
        return super().async_show_form(**kwargs)

    def async_show_menu(
        self,
        *,
        step_id: str | None = None,
        menu_options: Any = None,
        description_placeholders: dict[str, str] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Auto-inject dynamic start-screen & external API placeholders on step_id='user'."""
        merged_placeholders = description_placeholders
        if step_id == "user":
            base_ph = self.build_start_screen_placeholders()
            if description_placeholders:
                base_ph.update(description_placeholders)
            merged_placeholders = base_ph
        return super().async_show_menu(
            step_id=step_id,
            menu_options=menu_options,
            description_placeholders=merged_placeholders,
        )

    def async_show_start_screen(
        self,
        data_schema: Any = None,
        *,
        step_id: str = "user",
        errors: dict[str, str] | None = None,
        discovery_status: str | None = None,
        extra_hosts: list[str] | None = None,
        entry_data: dict[str, Any] | None = None,
        description_placeholders: dict[str, str] | None = None,
        suggested_values: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Render a unified dynamic start screen with external API transparency."""
        schema = data_schema
        if (
            schema is not None
            and suggested_values
            and hasattr(self, "add_suggested_values_to_schema")
        ):
            schema = self.add_suggested_values_to_schema(schema, suggested_values)
        placeholders = self.build_start_screen_placeholders(
            discovery_status=discovery_status,
            extra_hosts=extra_hosts,
            entry_data=entry_data,
            custom_placeholders=description_placeholders,
        )
        return self.async_show_form(
            step_id=step_id,
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    def async_show_search_picker(
        self,
        step_id: str,
        options: list[dict[str, str]],
        field_name: str,
        *,
        default: str | None = None,
        allow_manual: bool = False,
        allow_retry: bool = False,
        errors: dict[str, str] | None = None,
        description_placeholders: dict[str, str] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Display a standardized interactive search-result picker (list selector)."""
        is_de = self._flow_language() == "de"
        items = list(options)
        if allow_retry:
            items.append(
                {
                    "value": "__retry__",
                    "label": "🔍 Neue Suche starten" if is_de else "🔍 Search again",
                }
            )
        if allow_manual:
            items.append(
                {
                    "value": "__manual__",
                    "label": "✏️ Manuell eingeben" if is_de else "✏️ Enter manually",
                }
            )
        first_val = default or (items[0]["value"] if items else "")
        schema = vol.Schema(
            {
                vol.Required(field_name, default=first_val): build_select_selector(
                    items, mode="list"
                )
            }
        )
        return self.async_show_form(
            step_id=step_id,
            data_schema=schema,
            errors=errors,
            description_placeholders=description_placeholders,
        )

    def with_privacy_checkbox(
        self, schema: vol.Schema, default: bool = False
    ) -> vol.Schema:
        """Append the mandatory privacy acknowledgement checkbox to a single-step schema."""
        if not (self.PRIVACY_STEP_ENABLED and self.PRIVACY_REQUIRE_ACKNOWLEDGE):
            return schema
        return schema.extend(
            {
                vol.Required(CONF_PRIVACY_ACCEPTED, default=default): BooleanSelector(),
            }
        )

    def _should_prompt_privacy_step(self) -> bool:
        """Decide whether a separate privacy consent step is needed under PRIVACY_MODE."""
        mode = str(getattr(self, "PRIVACY_MODE", "auto")).lower()
        if not self.PRIVACY_STEP_ENABLED or mode in ("off", "banner_only"):
            return False
        if mode == "required":
            return True
        manifest = _read_manifest(self._package_dir())
        iot_class = str(manifest.get("iot_class") or "").lower()
        if iot_class.startswith("local") or iot_class == "calculated":
            return False
        return True

    async def async_finish_with_privacy(
        self,
        title: str,
        data: dict[str, Any],
        *,
        options: dict[str, Any] | None = None,
        inline_accepted: bool | None = None,
        scan_interval_seconds: int | None = None,
        extra_hosts: list[str] | None = None,
        data_scope: str | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Create the config entry or route through the dynamic privacy step."""
        clean_data = {k: v for k, v in data.items() if k != CONF_PRIVACY_ACCEPTED}
        is_import = (getattr(self, "context", None) or {}).get("source") == getattr(
            config_entries, "SOURCE_IMPORT", "import"
        )
        if (
            not self._should_prompt_privacy_step()
            or inline_accepted is True
            or is_import
        ):
            kwargs: dict[str, Any] = {"title": title, "data": clean_data}
            if options is not None:
                kwargs["options"] = options
            return self.async_create_entry(**kwargs)

        self._privacy_pending: dict[str, Any] = {
            "title": title,
            "data": clean_data,
            "options": options,
            "scan_interval_seconds": scan_interval_seconds,
            "extra_hosts": extra_hosts,
            "data_scope": data_scope,
        }
        return await self.async_step_privacy()

    async def async_step_privacy(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Display runtime-introspected data-processing summary and consent."""
        pending = getattr(self, "_privacy_pending", None) or {}
        errors: dict[str, str] = {}

        if user_input is not None:
            accepted = bool(user_input.get(CONF_PRIVACY_ACCEPTED, False))
            if self.PRIVACY_REQUIRE_ACKNOWLEDGE and not accepted:
                errors["base"] = "privacy_required"
            else:
                kwargs: dict[str, Any] = {
                    "title": pending.get("title") or "Integration",
                    "data": pending.get("data") or {},
                }
                if pending.get("options") is not None:
                    kwargs["options"] = pending["options"]
                return self.async_create_entry(**kwargs)

        placeholders = build_privacy_summary(
            self._package_dir(),
            pending.get("data") or {},
            extra_hosts=pending.get("extra_hosts"),
            scan_interval_seconds=pending.get("scan_interval_seconds"),
            data_scope=pending.get("data_scope"),
            lang=self._flow_language(),
        )
        schema = (
            vol.Schema(
                {vol.Required(CONF_PRIVACY_ACCEPTED, default=False): BooleanSelector()}
            )
            if self.PRIVACY_REQUIRE_ACKNOWLEDGE
            else vol.Schema({})
        )
        return self.async_show_form(
            step_id="privacy",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_reconfigure_entry(
        self,
        data_updates: dict[str, Any],
        *,
        title: str | None = None,
        options: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Update an existing config entry during reconfigure and reload."""
        entry = self._get_reconfigure_entry()
        kwargs: dict[str, Any] = {"data_updates": data_updates}
        if title is not None:
            kwargs["title"] = title
        if options is not None:
            kwargs["options"] = options
        return self.async_update_reload_and_abort(entry, **kwargs)

    async def async_reauth_entry(
        self,
        data_updates: dict[str, Any],
        *,
        title: str | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Update an existing config entry during reauth and reload."""
        entry = self._get_reauth_entry()
        kwargs: dict[str, Any] = {"data_updates": data_updates}
        if title is not None:
            kwargs["title"] = title
        return self.async_update_reload_and_abort(entry, **kwargs)


class BaseOptionsFlow(ProgressFlowMixin, _OPTIONS_FLOW_BASE):
    """Shared OptionsFlow base with automatic reload, collapsible sections, and menus."""

    def __init__(self, config_entry: Any = None) -> None:
        """Initialize without assigning deprecated self.config_entry."""
        if config_entry is not None:
            self._legacy_config_entry = config_entry

    @property
    def _entry(self) -> Any:
        """Return active ConfigEntry cleanly across HA 2025.12+ and unit test stubs."""
        try:
            entry = self.config_entry
            if entry is not None:
                return entry
        except (AttributeError, ValueError):
            pass
        return getattr(self, "_legacy_config_entry", None)

    def get_option(self, key: str, default: Any = None) -> Any:
        """Read option with fallback to config_entry.data and default."""
        entry = self._entry
        if entry is None:
            return default
        return entry.options.get(key, entry.data.get(key, default))

    def build_section_schema(
        self,
        sections: dict[str, tuple[dict[Any, Any], bool]],
        *,
        top_fields: dict[Any, Any] | None = None,
    ) -> vol.Schema:
        """Build a vol.Schema grouping fields into collapsible HA sections."""
        schema_dict: dict[Any, Any] = dict(top_fields or {})
        for sec_key, (fields, collapsed) in sections.items():
            if not fields:
                continue
            schema_dict[vol.Required(sec_key)] = build_section(
                vol.Schema(fields), collapsed=collapsed
            )
        return vol.Schema(schema_dict)

    @staticmethod
    def flatten_section_input(
        user_input: dict[str, Any],
        *,
        section_keys: set[str] | None = None,
    ) -> dict[str, Any]:
        """Flatten collapsible section sub-dicts back into flat entry.options keys."""
        flat: dict[str, Any] = {}
        for key, val in user_input.items():
            if isinstance(val, dict) and (section_keys is None or key in section_keys):
                flat.update(val)
            else:
                flat[key] = val
        return flat

    def async_show_options_menu(
        self,
        menu_options: list[str] | dict[str, str],
        *,
        step_id: str = "init",
        description_placeholders: dict[str, str] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Render a categorized options menu."""
        kwargs: dict[str, Any] = {"step_id": step_id, "menu_options": menu_options}
        if description_placeholders is not None:
            kwargs["description_placeholders"] = description_placeholders
        return self.async_show_menu(**kwargs)

    def async_save_options(
        self,
        updates: dict[str, Any],
        *,
        section_keys: set[str] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Merge flattened updates into existing entry.options and complete the flow."""
        flat = self.flatten_section_input(updates, section_keys=section_keys)
        entry = self._entry
        existing = dict(entry.options) if entry is not None else {}
        existing.update(flat)
        return self.async_create_entry(title="", data=existing)

    def build_scan_interval_field(
        self,
        key: str = "scan_interval",
        default: int = 300,
        min_val: int = 30,
        max_val: int = 86400,
        unit: str | None = "s",
    ) -> tuple[Any, Any]:
        """Return a standardized (vol.Optional, NumberSelector) pair for polling intervals."""
        current = int(self.get_option(key, default))
        cfg_kwargs: dict[str, Any] = {
            "min": min_val,
            "max": max_val,
            "step": 10,
            "mode": NumberSelectorMode.BOX,
        }
        if unit:
            cfg_kwargs["unit_of_measurement"] = unit
        return (
            vol.Optional(key, default=current),
            NumberSelector(NumberSelectorConfig(**cfg_kwargs)),
        )

    def build_runtime_tuning_schema(
        self,
        *,
        default_scan_interval: int = 300,
        min_scan_interval: int = 30,
        max_scan_interval: int = 86400,
        default_request_timeout: float = 15.0,
        default_startup_timeout: float = 8.0,
        default_max_backoff: int = 300,
        include_scan_interval: bool = True,
    ) -> dict[Any, Any]:
        """Return reusable OptionsFlow schema fields for flexible timeout/backoff/polling tuning."""
        fields: dict[Any, Any] = {}
        if include_scan_interval:
            k, v = self.build_scan_interval_field(
                default=default_scan_interval,
                min_val=min_scan_interval,
                max_val=max_scan_interval,
            )
            fields[k] = v
        fields[
            vol.Optional(
                "request_timeout",
                default=float(
                    self.get_option("request_timeout", default_request_timeout)
                ),
            )
        ] = NumberSelector(
            NumberSelectorConfig(
                min=1,
                max=120,
                step=1,
                mode=NumberSelectorMode.BOX,
                unit_of_measurement="s",
            )
        )
        fields[
            vol.Optional(
                "startup_timeout",
                default=float(
                    self.get_option("startup_timeout", default_startup_timeout)
                ),
            )
        ] = NumberSelector(
            NumberSelectorConfig(
                min=1,
                max=60,
                step=1,
                mode=NumberSelectorMode.BOX,
                unit_of_measurement="s",
            )
        )
        fields[
            vol.Optional(
                "max_backoff",
                default=int(self.get_option("max_backoff", default_max_backoff)),
            )
        ] = NumberSelector(
            NumberSelectorConfig(
                min=30,
                max=86400,
                step=30,
                mode=NumberSelectorMode.BOX,
                unit_of_measurement="s",
            )
        )
        return fields

    def build_entity_hygiene_schema(
        self,
        *,
        include_pruning: bool = False,
        default_ttl_hours: float = 24.0,
    ) -> dict[Any, Any]:
        """Return reusable OptionsFlow schema fields for attribute hygiene & stale entity pruning."""
        fields: dict[Any, Any] = {
            vol.Optional(
                "keep_empty_attributes",
                default=bool(self.get_option("keep_empty_attributes", False)),
            ): BooleanSelector(),
        }
        if include_pruning:
            fields[
                vol.Optional(
                    "prune_stale_entities",
                    default=bool(self.get_option("prune_stale_entities", True)),
                )
            ] = BooleanSelector()
            fields[
                vol.Optional(
                    "stale_entity_ttl_hours",
                    default=float(
                        self.get_option("stale_entity_ttl_hours", default_ttl_hours)
                    ),
                )
            ] = NumberSelector(
                NumberSelectorConfig(
                    min=0,
                    max=720,
                    step=1,
                    mode=NumberSelectorMode.BOX,
                    unit_of_measurement="h",
                )
            )
        return fields


__all__ = [
    "CONF_PRIVACY_ACCEPTED",
    "PRIVACY_TRANSLATIONS",
    "STANDARD_FLOW_TRANSLATIONS",
    "BaseConfigFlow",
    "BaseOptionsFlow",
    "NextStep",
    "ProgressFlowMixin",
    "async_cached_lookup",
    "async_discover_local_service",
    "async_ensure_application_credentials",
    "async_get_lan_gateways",
    "build_boolean_selector",
    "build_number_selector",
    "build_panel_deep_link",
    "build_password_selector",
    "build_privacy_summary",
    "build_section",
    "build_select_selector",
    "build_start_screen_summary",
    "build_text_selector",
    "build_url_selector",
    "discover_companion_entries",
    "format_external_apis",
    "introspect_integration_package",
    "is_hassio_environment",
    "map_connection_error",
    "normalize_hassio_discovery",
    "parse_url_input",
    "probe_candidate_hosts",
    "probe_candidate_urls",
    "read_local_api_token",
]
