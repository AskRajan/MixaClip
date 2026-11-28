"""
Unit tests for MixaClip video quality auto-detection and profile matching.
"""

from mixaclip.utils.video_info import get_matching_vertical_profile

def test_1080p60_matching():
    # 1920x1080 @ 60fps landscape -> 1080x1920 @ 60fps vertical
    w, h, fps = get_matching_vertical_profile(1920, 1080, 60)
    assert w == 1080, f"Expected width 1080, got {w}"
    assert h == 1920, f"Expected height 1920, got {h}"
    assert fps == 60, f"Expected fps 60, got {fps}"
    print("[PASS] test_1080p60_matching passed!")

def test_720p30_matching():
    # 1280x720 @ 30fps landscape -> 720x1280 @ 30fps vertical
    w, h, fps = get_matching_vertical_profile(1280, 720, 30)
    assert w == 720, f"Expected width 720, got {w}"
    assert h == 1280, f"Expected height 1280, got {h}"
    assert fps == 30, f"Expected fps 30, got {fps}"
    print("[PASS] test_720p30_matching passed!")

def test_4k60_matching():
    # 3840x2160 @ 60fps landscape -> 2160x3840 @ 60fps vertical
    w, h, fps = get_matching_vertical_profile(3840, 2160, 60)
    assert w == 2160, f"Expected width 2160, got {w}"
    assert h == 3840, f"Expected height 3840, got {h}"
    assert fps == 60, f"Expected fps 60, got {fps}"
    print("[PASS] test_4k60_matching passed!")

if __name__ == "__main__":
    test_1080p60_matching()
    test_720p30_matching()
    test_4k60_matching()
