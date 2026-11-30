"""Adapter CPU untuk bundle IndoBERT selected hasil grid M2.3."""

import json

import torch

from ml.indobert_grid import encode, inputs, load_bundle
from ml.schema import SCHEMA_VERSION, Aspect, Polarity, PredictionError


class IndoBertPredictor:
    def __init__(self, directory):
        self.model, self.tokenizer = load_bundle(directory)
        self.limit = json.loads((directory / "experiment.json").read_bytes())[
            "max_length"
        ]
        if (
            type(self.limit) is not int
            or not 0 < self.limit <= self.model.encoder.config.max_position_embeddings
        ):
            raise ValueError("max_length bundle tidak valid.")

    @torch.inference_mode()
    def predict(self, texts):
        if any(not isinstance(t, str) or not t.strip() or len(t) > 5000 for t in texts):
            raise PredictionError("Teks kosong atau di luar batas input.")
        predictions = []
        for text in texts:
            ids = encode(self.tokenizer, [{"text": text}], self.limit)
            logits = self.model(inputs(self.tokenizer, ids, "cpu"))
            labels = logits.argmax(-1)[0].tolist()
            predictions.append(
                {
                    "schema_version": SCHEMA_VERSION,
                    "model_version": "indobert-m23",
                    "aspects": [
                        {"aspect": aspect.name, "polarity": Polarity(label).name}
                        for aspect, label in zip(Aspect, labels, strict=True)
                    ],
                }
            )
        return predictions
