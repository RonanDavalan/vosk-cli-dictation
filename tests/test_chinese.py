# Chinois : texte sans espace entre les caractères, signes pleine chasse, et
# phrases vocales reconnues quel que soit le découpage des mots du modèle.

import copy

import pytest
import yaml

from config.config import Config, config
from config.selection import SUPPORTED_LANGS, system_language
from src.main import _display_width, _wrap_help_line
from src.recognition import only_punctuation, punctuation_words
from src.text_processing import TextProcessor
from src.voice_commands import (
    find_phrase,
    is_doubled,
    mean_confidence,
    normalize_tokens,
    phrase_tokens,
    remove_phrase_and_after,
    strip_one_repetition,
)


def fmt(raw):
    return TextProcessor("zh").process(raw)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("今天 天气 很 好", "今天天气很好"),
        ("你好 逗号 世界 句号", "你好，世界。"),
        ("你 好 逗 号 世 界 句 号", "你好，世界。"),
        ("你 是 谁 问号", "你是谁？"),
        ("太 好 了 感叹号", "太好了！"),
        ("苹果 顿号 香蕉", "苹果、香蕉"),
        ("如下 冒号 第一 分号 第二", "如下：第一；第二"),
        ("左括号 注意 右括号", "（注意）"),
        ("左引号 好 右引号", "“好”"),
        ("第一 行 换行 第二 行", "第一行\n第二行"),
        ("问号", "？"),
        ("使用 vosk 工具", "使用Vosk工具"),
        ("open source 软件", "open source软件"),
    ],
)
def test_chinese_text_has_no_space_and_full_width_marks(raw, expected):
    assert fmt(raw) == expected


def test_a_command_never_straddles_two_words():
    # « 疑问 » puis « 号码 » contient les caractères de « 问号 » à cheval.
    assert fmt("疑问 号码") == "疑问号码"


@pytest.mark.parametrize(
    "previous, text, expected",
    [
        ("今天。", "天气", ""),
        ("今天", "，", ""),
        ("好", "vosk", ""),
        ("hello", "world", " "),
    ],
)
def test_no_space_between_utterances(previous, text, expected):
    assert TextProcessor("zh").separator_before(previous, text) == expected


def test_whisper_text_keeps_its_marks_without_spaces():
    processor = TextProcessor("zh")
    assert processor.process("你好， 世界。", keep_case=True) == "你好，世界。"


def test_other_languages_keep_their_spaces():
    assert TextProcessor("en").process("hello comma world") == "Hello, world"


@pytest.mark.parametrize(
    "heard", ["开始 输入", "开 始 输 入", "开始输入", "好 的 开始 输入"]
)
def test_wake_phrase_matches_any_segmentation(heard):
    assert find_phrase(normalize_tokens(heard), phrase_tokens("开始输入")) != -1


def test_confidence_follows_the_words_that_carry_the_characters():
    words = [
        {"word": "好的", "conf": 0.1},
        {"word": "开始", "conf": 0.9},
        {"word": "输入", "conf": 0.7},
    ]
    tokens = normalize_tokens("好的 开始 输入")
    needle = phrase_tokens("开始输入")
    idx = find_phrase(tokens, needle)
    assert mean_confidence(words, idx, len(needle)) == pytest.approx(0.8)


def test_text_before_the_stop_phrase_is_kept():
    needle = phrase_tokens("停止输入")
    assert (
        TextProcessor("zh").process(
            remove_phrase_and_after("今天 很 好 停止 输入", needle)
        )
        == "今天很好"
    )
    assert remove_phrase_and_after("停止输入", needle) == ""


def test_stop_phrase_said_twice_is_typed_once():
    needle = phrase_tokens("停止输入")
    heard = "停止 输入 停止 输入"
    assert is_doubled(normalize_tokens(heard), needle)
    assert fmt(strip_one_repetition(heard, needle)) == "停止输入"


def test_punctuation_words_are_characters():
    words = punctuation_words("zh")
    assert {"逗", "号", "句", "问"} <= words


def test_chinese_is_a_supported_language():
    assert "zh" in SUPPORTED_LANGS
    assert "zh" in Config.SUPPORTED_CONFIG_LANGS
    assert system_language({"LANG": "zh_CN.UTF-8"}) == "zh"


def test_chinese_locale_picks_the_chinese_template(monkeypatch):
    monkeypatch.delenv("LANGUAGE", raising=False)
    monkeypatch.setenv("LANG", "zh_CN.UTF-8")
    assert Config._detect_config_lang() == "zh"


def test_an_older_user_file_receives_the_chinese_block():
    data = {
        "vosk_models": [{"name": "en", "path_relative": "vosk-model/en"}],
        "language_settings": {"en": {"punctuation": {"mode": "explicit"}}},
    }
    Config._fill_missing_languages(data, template_dirs=(None,))
    zh = data["language_settings"]["zh"]
    assert zh["voice_commands"]["wake_phrase"] == "开始 输入"
    assert zh["typography"]["word_spacing"] is False
    assert {
        "name": "zh",
        "path_relative": "vosk-model/vosk-model-small-cn-0.22",
    } in data["vosk_models"]
    assert data["language_settings"]["en"] == {"punctuation": {"mode": "explicit"}}


def test_a_user_block_is_never_replaced():
    data = {
        "vosk_models": [{"name": "zh", "path_relative": "ailleurs"}],
        "language_settings": {"zh": {"voice_commands": {"wake_phrase": "你好"}}},
    }
    before = copy.deepcopy(data)
    Config._fill_missing_languages(data, template_dirs=(None,))
    assert data["language_settings"]["zh"] == before["language_settings"]["zh"]
    assert [m for m in data["vosk_models"] if m["name"] == "zh"] == before[
        "vosk_models"
    ]


def test_every_template_carries_the_same_chinese_block():
    root = Config._template_directory()
    blocks = []
    for lang in Config.SUPPORTED_CONFIG_LANGS:
        with open(f"{root}/config.{lang}.yaml", encoding="utf-8") as f:
            blocks.append(yaml.safe_load(f)["language_settings"]["zh"])
    assert all(block == blocks[0] for block in blocks)


def test_wide_characters_count_as_two_columns():
    assert _display_width("中文：") == 6


def test_a_chinese_help_line_wraps_within_width():
    line = "  - " + "说开始输入或按下快捷键" * 8
    wrapped = _wrap_help_line(line)
    assert all(_display_width(part) <= 74 for part in wrapped.splitlines())
    assert wrapped.replace("\n", "").replace(" ", "") == line.replace(" ", "")


def test_delete_word_removes_one_chinese_character():
    processor = TextProcessor("zh")
    assert processor.drop_last_word("今天很好") == ("今天很", 1)
    assert TextProcessor("en").drop_last_word("one two ") == ("one ", 4)


def test_the_loaded_template_carries_the_chinese_phrases():
    # Les phrases gardent une espace entre les mots du vocabulaire du modèle :
    # la grammaire restreinte de Vosk les attend ainsi.
    assert (
        config.language_settings["zh"]["voice_commands"]["stop_phrase"] == "停止 输入"
    )


def test_delete_word_never_removes_more_than_it_counts():
    zh = TextProcessor("zh")
    assert zh.drop_last_word("你好。") == ("你好", 1)
    assert zh.drop_last_word("我用Vosk") == ("我用", 4)
    en = TextProcessor("en")
    assert en.drop_last_word("hello") == ("", 5)
    assert en.drop_last_word("one two three") == ("one two", 6)


@pytest.mark.parametrize("heard", ["你 好 标点 句号", "你 好 标 点 句 号"])
def test_explicit_trigger_matches_any_segmentation(heard):
    processor = TextProcessor("zh")
    processor.punctuation_mode = "explicit"
    assert processor.process(heard) == "你好。"


@pytest.mark.parametrize(
    "heard,expected",
    [("一起", False), ("中", False), ("句号", True), ("逗 号 句号", True)],
)
def test_only_whole_chinese_commands_count_as_punctuation(heard, expected):
    assert only_punctuation(heard, "zh") is expected
