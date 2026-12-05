import pytest
from pydantic import ValidationError

from contracts.schemas import ChatResponse


def test_niveau_indice_limite_a_4():
    with pytest.raises(ValidationError):
        ChatResponse(session_id="s1", reply="?", hint_level=5, model="fake")