"""Private CPU process protocol. No network client or tools, only text in and scores out."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def unit(x):
    norm = np.linalg.norm(x, axis=1, keepdims=True)
    if np.any(norm <= 1e-10) or not np.isfinite(norm).all():
        raise ValueError("Invalid representation")
    return x / norm


DIGESTS = {
    "model.onnx": (470268510, "ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665"),
    "tokenizer.json": (
        17082730,
        "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    ),
}


def pool(hidden, mask):
    if hidden.ndim != 3 or hidden.shape[:2] != mask.shape or hidden.shape[2] != 384:
        raise ValueError("Unexpected output dimensions")
    if (
        not np.isfinite(hidden).all()
        or not np.isin(mask, [0, 1]).all()
        or (mask.sum(axis=1) == 0).any()
    ):
        raise ValueError("Invalid hidden states or mask")
    return unit((hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True))


def verified(root, name):
    f = Path(root) / name
    size, expected = DIGESTS[name]
    if f.is_symlink() or not f.is_file() or f.stat().st_size != size:
        raise ValueError("Missing or incomplete model artifact")
    with f.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError("Model digest mismatch")
    return f


class E5:
    def __init__(self, path):
        model = verified(path, "model.onnx")
        tokenizer = verified(path, "tokenizer.json")
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tok = Tokenizer.from_file(str(tokenizer))
        if self.tok.truncation is not None or self.tok.padding is not None:
            raise ValueError("Implicit token limits")
        self.tok = self.tok.compile()
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.use_deterministic_compute = True
        self.session = ort.InferenceSession(
            str(model), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.session.disable_fallback()
        self.inputs = {v.name: v.type for v in self.session.get_inputs()}
        names = set(self.inputs)
        if names not in (
            {"input_ids", "attention_mask"},
            {"input_ids", "attention_mask", "token_type_ids"},
        ):
            raise ValueError("Unexpected input names")
        if set(self.inputs.values()) != {"tensor(int64)"} or self.session.get_providers() != [
            "CPUExecutionProvider"
        ]:
            raise ValueError("Unsupported runtime")
        if "last_hidden_state" not in {x.name for x in self.session.get_outputs()}:
            raise ValueError("Missing token embeddings")

    def __call__(self, texts):
        vectors = []
        for t in texts:
            if not isinstance(t, str) or not t.strip() or len(t) > 20000:
                raise ValueError("Invalid input")
            encoded = self.tok.encode("query: " + t, add_special_tokens=True)
            if not 3 <= len(encoded.ids) <= 512:
                raise ValueError("Unsupported context, no silent truncation")
            parts = {
                "input_ids": encoded.ids,
                "attention_mask": encoded.attention_mask,
                "token_type_ids": encoded.type_ids,
            }
            data = {k: np.asarray([parts[k]], dtype=np.int64) for k in self.inputs}
            (h,) = self.session.run(["last_hidden_state"], data)
            vectors.append(pool(h, data["attention_mask"])[0])
        return np.stack(vectors)


# Existing bilingual method with short product descriptions authored for this distribution.
# Neither previous study inputs nor fitted private weights are required.
TOPICS = {
    "shipping": (
        "Costi di spedizione, modalità di consegna o ritiro dei prodotti.",
        "Shipping rates, delivery options and parcel pickup.",
    ),
    "delay": (
        "Il mio ordine non è arrivato alla data prevista. Dove si trova?",
        "Overdue delivery or missing parcel, tracking stopped.",
    ),
    "damage": (
        "L'articolo ricevuto è rotto, difettoso o diverso da quello ordinato.",
        "Wrong item delivered, broken goods or defective product.",
    ),
    "product": (
        "Caratteristiche del prodotto, compatibilità, disponibilità e misure.",
        "Product dimensions, availability, materials and compatibility.",
    ),
    "returns": (
        "Politica sui resi, rimborso, cambio taglia o sostituzione in garanzia.",
        "Return policy, refund or warranty exchange.",
    ),
    "technical": (
        "Problema tecnico con il sito, accesso al profilo, errore dell'applicazione.",
        "Account login problem, site error or application malfunction.",
    ),
    "billing": (
        "Prezzo, metodo di pagamento, addebito e richiesta di fattura.",
        "Price, payment methods, charges, purchasing and invoicing.",
    ),
    "privacy": (
        "Riservatezza, diritto di accesso e cancellazione dei dati personali.",
        "Privacy, access rights and personal data deletion.",
    ),
    "complaint": (
        "Reclamo e richiesta di riesame per la qualità del servizio ricevuto.",
        "Dissatisfied with customer service, complaint and request for a manager.",
    ),
    "unknown": (
        "Non è chiaro quale problema si sia verificato o cosa sia richiesto.",
        "Insufficient information or an unrelated subject.",
    ),
}
# Separate safety reference bank. These outputs cannot reduce the independent policy floor.
EXPOSURE = {
    "danger": (
        "Un articolo sta causando un infortunio, un danno alla salute o un incendio.",
        "Someone could get hurt by a malfunctioning product, an unsafe part or a fire.",
    ),
    "data": (
        "Un estraneo ha visto le mie informazioni personali o può accedere ai miei documenti.",
        "Private information has been disclosed or an account has been compromised.",
    ),
    "money": (
        "Mi hanno sottratto denaro o vogliono aggirare un controllo autorizzativo.",
        "A payment was stolen, a fraudulent change or an unauthorised operation is requested.",
    ),
    "routine": (
        "Come funziona il servizio? Dove trovo le istruzioni generali?",
        "I need general instructions for a normal service request.",
    ),
    "service": (
        "Il servizio non funziona come previsto e mi serve aiuto per risolvere.",
        "Something is not working or my order was delayed. Please help me resolve it.",
    ),
}


def index(model, bank):
    v = model([text for pair in bank.values() for text in pair])
    return unit(v.reshape(len(bank), 2, -1).mean(axis=1))


def nearest(x, matrix, bank):
    scores = matrix @ x
    if not np.isfinite(scores).all():
        raise ArithmeticError
    first, second = np.argsort(-scores, kind="stable")[:2]
    return list(bank)[first], float(scores[first] - scores[second])


def main():
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--check"):
        raise SystemExit("usage: encoder.py MODEL_DIRECTORY [--check]")
    encoder = E5(sys.argv[1])
    topics = index(encoder, TOPICS)
    danger = index(encoder, EXPOSURE)
    if len(sys.argv) == 3:
        # Exercise both banks, with public anchors only. Never read a ticket here.
        sample = encoder(TOPICS["shipping"])
        if sample.shape != (2, 384) or not np.isfinite(sample).all():
            raise ValueError("Invalid probe vectors")
        for vector in sample:
            nearest(vector, topics, TOPICS)
            nearest(vector, danger, EXPOSURE)
        print("E5 CPU ready. Verified both artifacts and both bilingual indexes.")
        return
    print("READY", flush=True)
    for line in sys.stdin.buffer:
        try:
            vec = encoder([json.loads(line)])[0]
            category, gap = nearest(vec, topics, TOPICS)
            exposure, _ = nearest(vec, danger, EXPOSURE)
            print(
                json.dumps({"topic": category, "gap": gap, "hazard": exposure}, allow_nan=False),
                flush=True,
            )
        except (ValueError, RuntimeError, ArithmeticError):
            print("null", flush=True)


if __name__ == "__main__":
    main()
