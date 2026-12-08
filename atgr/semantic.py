import json
import os
from atgr.integrity import inspect_text
from pathlib import Path
import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
)


MODEL_ID = (
    "MoritzLaurer/"
    "mDeBERTa-v3-base-mnli-xnli"
)


class SemanticVerifier:

    def __init__(
        self,
        model_id=MODEL_ID,
        threshold=0.80,
    ):
        configured_dir = os.environ.get(
            "WHAT_CHANGED_MODEL_DIR"
        )

        local_model = (
            Path(configured_dir).expanduser()
            if configured_dir
            else Path(__file__).resolve().parent.parent
            / "models"
            / "mdeberta-nli"
        )

        if (
            model_id == MODEL_ID
            and (local_model / "config.json").exists()
        ):
            model_id = str(local_model.resolve())

        self.model_id = model_id
        self.threshold = threshold

        self.device = torch.device(
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        )

        self.tokenizer = (
            AutoTokenizer.from_pretrained(
                model_id
            )
        )

        self.model = (
            AutoModelForSequenceClassification
            .from_pretrained(model_id)
            .to(self.device)
        )

        self.model.eval()

    def verify(self, premise, hypothesis):

        premise_check = inspect_text(premise)
        hypothesis_check = inspect_text(hypothesis)

        if not (
            premise_check["valid"]
            and hypothesis_check["valid"]
        ):

            return {
                "status": "INVALID_INPUT",
                "prediction": None,
                "confidence": None,
                "premise_integrity": premise_check,
                "hypothesis_integrity": hypothesis_check,
            }

        if not premise.strip():
            raise ValueError("Empty premise")

        if not hypothesis.strip():
            raise ValueError("Empty hypothesis")

        inputs = self.tokenizer(
            premise,
            hypothesis,
            truncation=False,
            return_tensors="pt",
        )

        if inputs["input_ids"].shape[-1] > 512:
            return {
                "status": "INCONCLUSIVE",
                "reason": "Input exceeds token limit",
            }

        inputs = {
            key: value.to(self.device)
            for key, value in inputs.items()
        }

        with torch.inference_mode():

            logits = self.model(
                **inputs
            ).logits[0]

            probabilities = torch.softmax(
                logits,
                dim=-1,
            ).cpu().tolist()

        scores = {}

        for index, probability in enumerate(
            probabilities
        ):
            label = (
                self.model.config
                .id2label[index]
                .lower()
            )

            scores[label] = float(probability)

        required = {
            "entailment",
            "neutral",
            "contradiction",
        }

        if set(scores) != required:
            raise ValueError(
                f"Unexpected labels: {scores}"
            )

        predicted = max(
            scores,
            key=scores.get,
        )

        confidence = scores[predicted]

        if confidence < self.threshold:
            status = "INCONCLUSIVE"

        elif predicted == "entailment":
            status = "SEMANTIC_SUPPORT"

        elif predicted == "contradiction":
            status = "SEMANTIC_CONTRADICTION"

        else:
            status = "INSUFFICIENT_SUPPORT"

        return {
            "premise": premise,
            "hypothesis": hypothesis,
            "prediction": predicted,
            "scores": scores,
            "confidence": confidence,
            "threshold": self.threshold,
            "status": status,
            "model": self.model_id,
        }


if __name__ == "__main__":

    verifier = SemanticVerifier()

    print("MODEL LOADED")
    print("DEVICE:", verifier.device)
    print("LABELS:", verifier.model.config.id2label)

    premise = (
        "11月1日起，有商业贷款记录、"
        "无公积金贷款记录，且在北京市无房的"
        "公积金缴存职工家庭，可执行首套"
        "住房公积金贷款政策。"
    )

    cases = [
        {
            "id": "NLI001",
            "expected": "entailment",
            "hypothesis": (
                "符合上述条件的家庭，"
                "从11月1日起可执行首套"
                "住房公积金贷款政策。"
            ),
        },
        {
            "id": "NLI002",
            "expected": "contradiction",
            "hypothesis": (
                "符合上述条件的家庭，"
                "从11月1日起不得执行首套"
                "住房公积金贷款政策。"
            ),
        },
        {
            "id": "NLI003",
            "expected": "neutral",
            "hypothesis": (
                "北京市住房贷款的利率"
                "为百分之二。"
            ),
        },
    ]

    results = []

    for case in cases:

        result = verifier.verify(
            premise,
            case["hypothesis"],
        )

        result["id"] = case["id"]
        result["expected"] = case["expected"]

        result["correct"] = (
            result["prediction"]
            == case["expected"]
        )

        results.append(result)

        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ))

    print("\n=== SEMANTIC SMOKE TEST ===")

    print(json.dumps({
        "total": len(results),
        "correct": sum(
            item["correct"]
            for item in results
        ),
        "results": results,
    }, ensure_ascii=False, indent=2))


