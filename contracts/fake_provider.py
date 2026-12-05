from contracts.provider import Message, ModelReply


class FakeProvider:
    def generate(self, messages: list[Message]) -> ModelReply:
        return ModelReply(
            text="À la dernière itération, quelle est la valeur de i ?",
            model="fake",
            latency_ms=0.0,
        )