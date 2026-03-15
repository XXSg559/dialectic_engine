from prompts import DENOISE_SYSTEM

def test_denoise_system_is_non_empty_string():
    assert isinstance(DENOISE_SYSTEM, str)
    assert len(DENOISE_SYSTEM) > 0

def test_denoise_system_preserves_instruction():
    assert "保留" in DENOISE_SYSTEM

def test_denoise_system_remove_instruction():
    assert "去除" in DENOISE_SYSTEM
