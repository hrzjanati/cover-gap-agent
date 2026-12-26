import pytest


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({}, 201),  # curl, scripts
        ({"Sec-Fetch-Site": "same-origin"}, 201),
        ({"Sec-Fetch-Site": "cross-site"}, 403),
        ({"Sec-Fetch-Site": "same-site"}, 403),  # another port on localhost
        ({"Origin": "http://testserver"}, 201),
        ({"Origin": "https://evil.example"}, 403),
        ({"Origin": "null"}, 403),
    ],
)
def test_other_sites_cannot_start_work(client, headers, status):
    assert client.post("/api/sample", headers=headers).status_code == status


def test_links_from_other_sites_still_open_the_page(client):
    assert client.get("/", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200
