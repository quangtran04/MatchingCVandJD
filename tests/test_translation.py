from app.application import translation


def test_should_skip_technical_and_contact_strings() -> None:
    assert translation.should_skip_translation("Python")
    assert translation.should_skip_translation("PyTorch")
    assert translation.should_skip_translation("CI/CD")
    assert translation.should_skip_translation("user@example.com")
    assert translation.should_skip_translation("2024 - 2026")
    assert not translation.should_skip_translation("Xây dựng hệ thống AI Agent sử dụng LLM")
    assert not translation.should_skip_translation("Develop web interfaces with React")


def test_translate_texts_batches_and_caches(monkeypatch) -> None:
    calls: list[str] = []

    def fake_google(
        text: str, target_lang: str, source_lang: str = "auto", timeout: float = 8.0
    ) -> str:
        calls.append(text)
        return text.replace("Xây dựng API", "Build API").replace("Hà Nội", "Hanoi")

    translation._CACHE.clear()
    monkeypatch.setattr(translation, "_google_translate_raw", fake_google)

    inputs = ["Xây dựng API", "Hà Nội", "Python", "Xây dựng API"]
    first = translation.translate_texts(inputs, "en")
    assert first["Xây dựng API"] == "Build API"
    assert first["Hà Nội"] == "Hanoi"
    assert first["Python"] == "Python"
    assert len(calls) == 1

    # Second call should hit in-memory cache with 0 network calls
    second = translation.translate_texts(inputs, "en")
    assert second == first
    assert len(calls) == 1


def test_translate_english_jd_to_vietnamese_skips_existing_vietnamese(monkeypatch) -> None:
    calls: list[str] = []

    def fake_google(
        text: str, target_lang: str, source_lang: str = "auto", timeout: float = 8.0
    ) -> str:
        calls.append(f"{source_lang}->{target_lang}:{text}")
        return text.replace(
            "Develop web interfaces with React", "Phát triển giao diện web với React"
        )

    translation._CACHE.clear()
    monkeypatch.setattr(translation, "_google_translate_raw", fake_google)

    out = translation.translate_texts(
        [
            "Develop web interfaces with React",
            "Full-time",
            "Xây dựng hệ thống backend tại Hà Nội",
            "React",
        ],
        "vi",
    )
    assert out["Develop web interfaces with React"] == "Phát triển giao diện web với React"
    assert out["Full-time"] == "Toàn thời gian"
    assert out["Xây dựng hệ thống backend tại Hà Nội"] == "Xây dựng hệ thống backend tại Hà Nội"
    assert out["React"] == "React"
    assert len(calls) == 1


def test_degree_abbreviation_normalization_and_cleanup() -> None:
    prepared = translation._prepare_for_translation(
        "B.Eng. in Information Technology, HCMC University of Technology", "vi"
    )
    assert prepared == "Bachelor of Engineering in Information Technology, HCMC University of Technology"
    cleaned = translation._postprocess_translation(
        "B.Eng. Kỹ sư Công nghệ thông tin, Đại học Bách khoa TP.HCM", "vi"
    )
    assert cleaned == "Kỹ sư Công nghệ thông tin, Đại học Bách khoa TP.HCM"


def test_mixed_vietnamese_and_english_text_is_not_skipped_for_vi() -> None:
    mixed = (
        "Vận hành cụm Kubernetes chạy hơn 74 microservice với Docker "
        "Provisioned AWS infrastructure using Terraform across 17+ environments "
        "Thiết lập giám sát, cảnh báo, giảm 23% thời gian xử lý sự cố "
        "Built and maintained CI/CD pipelines with Jenkins/GitLab CI, cutting release time by 15%"
    )
    pure_vi = "Vận hành cụm Kubernetes chạy hơn 74 microservice với Docker và Terraform"
    assert not translation.should_skip_translation(mixed, "vi")
    assert translation.should_skip_translation(pure_vi, "vi")


def test_skip_already_english_when_target_is_en() -> None:
    assert translation.should_skip_translation("Develop web interfaces with React", "en")
    assert not translation.should_skip_translation("Phát triển giao diện web với React", "en")
    assert not translation.should_skip_translation("Kinh nghiem lam viec tai Ha Noi", "en")


def test_fallback_to_mymemory_when_google_fails(monkeypatch) -> None:
    translation._CACHE.clear()
    monkeypatch.setattr(translation, "_GOOGLE_COOLDOWN_UNTIL", 0.0)
    monkeypatch.setattr(translation, "_google_translate_raw", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        translation,
        "_mymemory_translate_raw",
        lambda text, target_lang, source_lang="auto", timeout=8.0: (
            "Build backend API" if text == "Xây dựng API backend" else None
        ),
    )

    translations, failed = translation.translate_texts_with_status(
        ["Xây dựng API backend"], "en"
    )
    assert translations["Xây dựng API backend"] == "Build backend API"
    assert failed == []


def test_failed_translation_does_not_poison_cache(monkeypatch) -> None:
    translation._CACHE.clear()
    monkeypatch.setattr(translation, "_GOOGLE_COOLDOWN_UNTIL", 0.0)
    monkeypatch.setattr(translation, "_google_translate_raw", lambda *args, **kwargs: None)
    monkeypatch.setattr(translation, "_mymemory_translate_raw", lambda *args, **kwargs: None)

    first, failed = translation.translate_texts_with_status(["Quản lý cơ sở dữ liệu"], "en")
    assert first["Quản lý cơ sở dữ liệu"] == "Quản lý cơ sở dữ liệu"
    assert failed == ["Quản lý cơ sở dữ liệu"]
    assert ("en", "Quản lý cơ sở dữ liệu") not in translation._CACHE

    # Once a provider recovers, retry should translate instead of returning stale untranslated cache
    monkeypatch.setattr(
        translation,
        "_mymemory_translate_raw",
        lambda text, target_lang, source_lang="auto", timeout=8.0: "Database management",
    )
    second, failed2 = translation.translate_texts_with_status(["Quản lý cơ sở dữ liệu"], "en")
    assert second["Quản lý cơ sở dữ liệu"] == "Database management"
    assert failed2 == []




