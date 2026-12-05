from contracts.fake_provider import FakeProvider
from contracts.provider import Message


def test_fake_provider_repond():
    reply = FakeProvider().generate([Message(role="user", content="mon code plante")])

    assert reply.model == "fake"
    assert reply.text.endswith("?")