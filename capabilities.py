def report(bot_configured: bool = False, admin_configured: bool = False, fal_key_present: bool = False):
    return {
        "dashboard": "ready",
        "backend_api": "ready",
        "consent_storage": "ready",
        "bale_bot": "configured_waiting_for_webhook_test" if bot_configured else "not_configured_missing_bot_token_and_webhook_secret",
        "admin_security": "configured" if admin_configured else "locked_until_admin_api_key_is_set",
        "fal_ai": "key_present_model_not_selected_or_verified" if fal_key_present else "not_configured_optional",
        "audio_engine": "interface_only_no_model",
        "avatar_engine": "interface_only_no_model",
        "lip_sync": "not_implemented",
        "bale_live_call": "unverified_not_connected",
    }
