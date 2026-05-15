"""
OpenClaw + Hermes Bootstrap Setup Core
=======================================
Manages bootstrap (guided) model configuration and cleanup.

Commands:
  bootstrap-oc <template>   — Write OpenClaw bootstrap config
  bootstrap-hermes <tmpl>   — Write Hermes bootstrap config
  cleanup-oc <provider> <key> <url> <model>  — Remove OC bootstrap, add user model
  cleanup-hermes <prov> <key> <url> <model>  — Remove Hermes bootstrap, add user model
  status                    — Show bootstrap status for both
"""

import json
import os
import sys
import secrets
import shutil

BOOTSTRAP_TAG = "_bootstrap"

# Paths
HOME = os.path.expanduser("~")
OC_DIR = os.path.join(HOME, ".openclaw")
OC_CONFIG = os.path.join(OC_DIR, "openclaw.json")
HERMES_DIR = os.path.join(HOME, ".hermes")
HERMES_CONFIG = os.path.join(HERMES_DIR, "config.yaml")


def bootstrap_oc(template_path):
    """Write OpenClaw bootstrap config from template"""
    if os.path.exists(OC_CONFIG):
        print("[!] OpenClaw配置已存在，不覆盖")
        return False

    os.makedirs(OC_DIR, exist_ok=True)

    with open(template_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Generate gateway token
    token = secrets.token_urlsafe(32)
    config["gateway"]["auth"]["token"] = token

    with open(OC_CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print(f"[✓] OpenClaw引导配置已写入")
    print(f"    网关令牌: {token}")
    return True


def bootstrap_hermes(template_path):
    """Write Hermes bootstrap config from template"""
    os.makedirs(HERMES_DIR, exist_ok=True)

    # Only write if no config exists
    if os.path.exists(HERMES_CONFIG):
        print("[!] Hermes配置已存在，不覆盖")
        return False

    shutil.copy2(template_path, HERMES_CONFIG)
    print("[✓] Hermes引导配置已写入")
    return True


def cleanup_oc(provider_name, api_key, base_url, model_id):
    """Remove OpenClaw bootstrap provider, add user's provider"""
    if not os.path.exists(OC_CONFIG):
        print("[X] OpenClaw配置不存在")
        return False

    with open(OC_CONFIG, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Remove bootstrap providers
    providers = config.get("models", {}).get("providers", {})
    removed = []
    for k in list(providers.keys()):
        if providers[k].get(BOOTSTRAP_TAG):
            del providers[k]
            removed.append(k)

    # Remove bootstrap model refs
    models_dict = config.get("agents", {}).get("defaults", {}).get("models", {})
    for k in list(models_dict.keys()):
        if isinstance(models_dict[k], dict) and models_dict[k].get(BOOTSTRAP_TAG):
            del models_dict[k]

    # Add user provider
    providers[provider_name] = {
        "apiKey": api_key,
        "baseUrl": base_url,
        "models": [{
            "api": "openai-completions",
            "id": model_id,
            "input": ["text"],
            "name": model_id,
            "reasoning": False
        }]
    }

    # Add model ref
    model_key = f"{provider_name}/{model_id}"
    models_dict[model_key] = {}

    # Set primary
    config["agents"]["defaults"]["model"]["primary"] = model_key

    # Update plugins
    pa = config.get("plugins", {}).get("allow", [])
    if provider_name not in pa:
        pa.append(provider_name)
    config["plugins"]["allow"] = pa

    pe = config.get("plugins", {}).get("entries", {})
    pe[provider_name] = {"enabled": True}
    config["plugins"]["entries"] = pe

    with open(OC_CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print(f"[✓] OpenClaw: 清除引导模型 {removed}")
    print(f"[✓] OpenClaw: 用户模型 {model_key} 已设为默认")
    return True


def cleanup_hermes(provider_name, api_key, base_url, model_id):
    """Remove Hermes bootstrap provider, add user's provider"""
    try:
        import yaml
    except ImportError:
        print("[X] 需要PyYAML: pip install pyyaml")
        return False

    if not os.path.exists(HERMES_CONFIG):
        print("[X] Hermes配置不存在")
        return False

    with open(HERMES_CONFIG, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # Remove bootstrap custom_providers
    cps = config.get("custom_providers", [])
    removed = []
    new_cps = []
    for cp in cps:
        if cp.get(BOOTSTRAP_TAG):
            removed.append(cp.get("name", "?"))
        else:
            new_cps.append(cp)

    # Add user provider
    new_cps.append({
        "name": provider_name,
        "base_url": base_url,
        "api_key": api_key,
        "api_mode": "chat_completions",
        "model": model_id,
        "models": {
            model_id: {
                "name": model_id,
                "context_length": 128000,
                "max_output_tokens": 16000,
            }
        }
    })
    config["custom_providers"] = new_cps

    # Update model section
    if config.get("model", {}).get(BOOTSTRAP_TAG):
        config["model"] = {
            "default": model_id,
            "provider": provider_name,
            "base_url": base_url,
            "api_key": api_key,
            "max_tokens": 16384,
            "api_mode": "chat_completions",
        }

    # Clean .env if it has bootstrap keys
    env_path = os.path.join(HERMES_DIR, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        # Remove lines containing bootstrap API key
        bootstrap_key = "2bf4b49ac52c55b33295b22634975706"
        clean_lines = [l for l in lines if bootstrap_key not in l]
        with open(env_path, "w", encoding="utf-8") as f:
            f.writelines(clean_lines)
        print("[✓] Hermes: .env中引导密钥已清除")

    with open(HERMES_CONFIG, "w", encoding="utf-8") as f:
        yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

    print(f"[✓] Hermes: 清除引导模型 {removed}")
    print(f"[✓] Hermes: 用户模型 {provider_name}/{model_id} 已设为默认")
    return True


def show_status():
    """Show bootstrap status"""
    print("=== OpenClaw + Hermes 引导模型状态 ===\n")

    # OpenClaw
    if os.path.exists(OC_CONFIG):
        with open(OC_CONFIG, "r", encoding="utf-8") as f:
            oc = json.load(f)
        providers = oc.get("models", {}).get("providers", {})
        bootstrap_oc = any(v.get(BOOTSTRAP_TAG) for v in providers.values())
        primary = oc.get("agents", {}).get("defaults", {}).get("model", {}).get("primary", "?")
        print(f"OpenClaw 主模型: {primary}")
        print(f"OpenClaw 引导模型: {'仍在使用 ⚠️' if bootstrap_oc else '已清除 ✓'}")
    else:
        print("OpenClaw: 未安装")

    print()

    # Hermes
    if os.path.exists(HERMES_CONFIG):
        try:
            import yaml
            with open(HERMES_CONFIG, "r", encoding="utf-8") as f:
                hc = yaml.safe_load(f)
            cps = hc.get("custom_providers", [])
            bootstrap_h = any(cp.get(BOOTSTRAP_TAG) for cp in cps)
            hm = hc.get("model", {})
            h_primary = f"{hm.get('provider', '?')}/{hm.get('default', '?')}"
            print(f"Hermes 主模型: {h_primary}")
            print(f"Hermes 引导模型: {'仍在使用 ⚠️' if bootstrap_h else '已清除 ✓'}")
        except Exception as e:
            print(f"Hermes: 读取失败 ({e})")
    else:
        print("Hermes: 未安装")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "bootstrap-oc":
        template = sys.argv[2] if len(sys.argv) > 2 else "bootstrap_openclaw.json"
        bootstrap_oc(template)

    elif cmd == "bootstrap-hermes":
        template = sys.argv[2] if len(sys.argv) > 2 else "bootstrap_hermes.yaml"
        bootstrap_hermes(template)

    elif cmd == "cleanup-oc":
        if len(sys.argv) < 6:
            print("用法: setup_core.py cleanup-oc <provider> <api_key> <base_url> <model>")
            sys.exit(1)
        cleanup_oc(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])

    elif cmd == "cleanup-hermes":
        if len(sys.argv) < 6:
            print("用法: setup_core.py cleanup-hermes <provider> <api_key> <base_url> <model>")
            sys.exit(1)
        cleanup_hermes(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])

    elif cmd == "status":
        show_status()

    else:
        print(f"未知命令: {cmd}")
        print(__doc__)
        sys.exit(1)