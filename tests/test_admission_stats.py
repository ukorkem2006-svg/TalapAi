import re

from app import create_app


def test_admission_displays_official_statistics_in_collapsed_section(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "admission.sqlite")})
    client = app.test_client()
    response = client.get("/admission")
    assert response.status_code == 200

    html = response.get_data(as_text=True)
    disclosure = re.search(r'<details\b([^>]*)\bid="admission-statistics"([^>]*)>', html)
    assert disclosure is not None
    assert not re.search(r"\bopen\b", "".join(disclosure.groups()))
    assert "208,9 мың" in html
    assert "127 041" in html
    assert "Өтініш" in html
    assert "https://testcenter.kz/?page_id=23360" in html
    assert "https://www.gov.kz/org/enbek/press/news/details/1310734?lang=kk" in html
    assert client.get("/static/admission-stats.css").status_code == 200
