"""Startup must honor custom API endpoints saved in auth.json."""

from types import SimpleNamespace

import pytest

from pith_llm.auth.manager import AuthManager
from pith_coding import model_catalog
from pith_coding.settings import Settings


@pytest.mark.anyio
async def test_rpc_prefers_project_credentials(tmp_path, monkeypatch):
    from pith_coding.paths import AgentPaths
    from pith_coding.rpc_server import RpcServer
    from pith_coding.settings import save_settings

    monkeypatch.delenv("DEEPSEEK_BASE_URL", raising=False)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    paths = AgentPaths(home=tmp_path / "global")
    AuthManager(auth_path=paths.auth_path).set_api_key("deepseek", "global-key")
    local_auth = AuthManager(auth_path=paths.project_auth_path(workspace))
    endpoint = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    local_auth.set_api_key("deepseek", "project-key", base_url=endpoint)
    save_settings(
        Settings(default_model="deepseek/deepseek-v4.1-flash"),
        paths.project_settings_path(workspace),
    )
    server = RpcServer(paths=paths)

    response = await server.handle_request(
        {"id": 1, "method": "initialize", "params": {"workspace": str(workspace), "no_session": True}}
    )

    assert response["result"]["model"] == "deepseek-v4.1-flash"
    assert server.auth_mgr.auth_path == paths.project_auth_path(workspace).resolve()
    assert server.agent.llm.config.api_key == "project-key"
    assert server.agent.llm.config.base_url == endpoint

    local_auth.set_api_key("deepseek", "updated-project-key", base_url=endpoint)
    reload_response = await server.handle_request({"id": 2, "method": "resource_reload", "params": {}})
    assert "error" not in reload_response
    assert server.agent.llm.config.api_key == "updated-project-key"
    assert server.agent.llm.config.base_url == endpoint


@pytest.mark.parametrize("provider", ["deepseek", "openai", "anthropic"])
@pytest.mark.parametrize("env_override", [False, True])
def test_initial_llm_uses_saved_endpoint(tmp_path, monkeypatch, provider, env_override):
    saved_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    override_url = "https://override.example/v1"
    monkeypatch.delenv(f"{provider.upper()}_BASE_URL", raising=False)
    monkeypatch.delenv(f"{provider.upper()}_API_KEY", raising=False)
    if env_override:
        monkeypatch.setenv(f"{provider.upper()}_BASE_URL", override_url)
    monkeypatch.setattr(model_catalog, "LLM", lambda config: SimpleNamespace(config=config))
    auth = AuthManager(auth_path=tmp_path / "auth.json")
    auth.set_api_key(provider, "test-key", base_url=saved_url)
    settings = Settings(default_model=f"{provider}/deepseek-v4.1-flash")

    llm = model_catalog.resolve_initial_llm(tmp_path, None, settings, auth)

    assert llm.config.provider == provider
    assert llm.config.model == "deepseek-v4.1-flash"
    assert llm.config.api_key == "test-key"
    assert llm.config.base_url == (override_url if env_override else saved_url)
