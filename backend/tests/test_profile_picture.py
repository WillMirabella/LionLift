import base64

import pytest

from routes.browse import MAX_PICTURE_BYTES
from tests.conftest import auth_header

pytestmark = pytest.mark.db

URL = "/api/users/me/picture"
JPEG = b"\xff\xd8\xff\xe0 first picture"
OTHER_JPEG = b"\xff\xd8\xff\xe0 second picture"


def body(data):
    return {"image": base64.b64encode(data).decode()}


def test_picture_is_saved_replaced_and_seen_by_others(client, save_user):
    _, user_id = save_user("abc123@psu.edu")
    save_user("xyz789@psu.edu")
    for picture in (JPEG, OTHER_JPEG):
        assert client.post(URL, json=body(picture), headers=auth_header("abc123@psu.edu")).status_code == 200
        response = client.get(f"/api/users/{user_id}/picture", headers=auth_header("xyz789@psu.edu"))
        assert response.status_code == 200
        assert response.mimetype == "image/jpeg"
        assert response.data == picture


def test_user_without_a_picture_is_404(client, save_user):
    _, user_id = save_user("abc123@psu.edu")
    assert client.get(f"/api/users/{user_id}/picture", headers=auth_header("abc123@psu.edu")).status_code == 404


def test_pictures_need_a_login(client, save_user):
    _, user_id = save_user("abc123@psu.edu")
    assert client.post(URL, json=body(JPEG)).status_code == 401
    assert client.get(f"/api/users/{user_id}/picture").status_code == 401


@pytest.mark.parametrize("bad", [
    {},
    [],
    {"image": 5},
    {"image": "not base64!"},
    {"image": "é"},
    body(b"<svg></svg>"),
    body(JPEG + b"0" * MAX_PICTURE_BYTES),
])
def test_bad_pictures_are_refused(client, save_user, bad):
    _, user_id = save_user("abc123@psu.edu")
    headers = auth_header("abc123@psu.edu")
    assert client.post(URL, json=bad, headers=headers).status_code == 400
    assert client.get(f"/api/users/{user_id}/picture", headers=headers).status_code == 404
