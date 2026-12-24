"""Scanner tests. Inputs are hand-written fixtures (tests/fixtures/scanner/) or inline strings."""

from pathlib import Path

from o2c.scanner import scan_path, scan_source
from o2c.scanner_eval import evaluate_dir

FIXTURES = Path(__file__).parent / "fixtures" / "scanner"


def test_fixture_labels_cover_every_fixture():
    pys = sorted(p.stem for p in FIXTURES.glob("f*.py"))
    labels = sorted(p.name.replace(".expected.json", "") for p in FIXTURES.glob("*.expected.json"))
    assert pys == labels
    assert len(pys) == 34  # f01-f30 by the scanner's author, f31-f34 from the reviewer


def test_fixture_accuracy_no_misses_no_false_positives():
    s = evaluate_dir(FIXTURES)["summary"]
    assert s["call_sites_missed"] == 0
    assert s["call_sites_false_positives"] == 0
    assert s["call_sites_found"] == s["call_sites_expected"] == 32
    assert s["clients"]["false_positives"] == 0


def test_openrouter_base_url_from_constant():
    src = (
        "from openai import OpenAI\nURL = 'https://openrouter.ai/api/v1'\n"
        "c = OpenAI(base_url=URL)\n"
    )
    r = scan_source(src)
    assert [(c.cls, c.provider) for c in r.clients] == [("OpenAI", "openrouter")]


def test_dynamic_model_and_stream_flags():
    src = (
        "import openai\nc = openai.OpenAI()\n"
        "def f(m, s):\n"
        "    return c.chat.completions.create(model=m, messages=[], stream=s)\n"
    )
    (site,) = scan_source(src).call_sites
    assert site.model is None and site.model_expr == "m"
    assert site.stream is None
    assert [w.name for w in scan_source(src).wrappers] == ["f"]


def test_fields_follow_aliases_and_strip_method_calls():
    src = (
        "from openai import OpenAI\nc = OpenAI()\n"
        "def f():\n"
        "    r = c.chat.completions.create(model='x', messages=[])\n"
        "    ch = r.choices[0]\n"
        "    return ch.message.content.strip(), r.usage.prompt_tokens\n"
    )
    (site,) = scan_source(src).call_sites
    assert set(site.fields) == {"choices[0].message.content", "usage.prompt_tokens"}


def test_anthropic_and_lookalikes_are_not_reported():
    r = scan_path(FIXTURES / "f25_negative_anthropic.py")
    assert r.call_sites == [] and r.clients == []
    r = scan_path(FIXTURES / "f27_negative_lookalike.py")
    assert r.call_sites == []


def test_syntax_error_is_recorded_not_raised(tmp_path):
    (tmp_path / "bad.py").write_text("def (:\n")
    (tmp_path / "ok.py").write_text("import openai\nopenai.chat.completions.create(model='m')\n")
    r = scan_path(tmp_path)
    assert r.files_scanned == 1
    assert r.errors and r.errors[0]["file"] == "bad.py"
    assert len(r.call_sites) == 1
