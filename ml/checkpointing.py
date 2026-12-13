"""Checkpoint epoch lokal untuk eksperimen IndoBERT; tidak dipakai worker."""

import os

import torch


def save_epoch(path, model, optimizer, scheduler, epoch, identity, state, rng):
    """Tulis satu checkpoint utuh secara atomik setelah epoch selesai."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "epoch": epoch,
        "identity": identity,
        "state": state,
        "model": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "scheduler": scheduler.state_dict(),
        "shuffle_rng": rng.getstate(),
        "torch_rng": torch.get_rng_state(),
        "cuda_rng": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
    }
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        torch.save(payload, temporary)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def restore_epoch(path, model, optimizer, scheduler, identity, rng, device):
    """Pulihkan bobot, optimizer, scheduler dan RNG dari checkpoint tepercaya."""
    payload = torch.load(path, map_location=device, weights_only=True)
    if payload.get("identity") != identity:
        raise ValueError("Checkpoint tidak cocok dengan konfigurasi/data run ini.")
    model.load_state_dict(payload["model"])
    optimizer.load_state_dict(payload["optimizer"])
    scheduler.load_state_dict(payload["scheduler"])
    rng.setstate(payload["shuffle_rng"])
    torch.set_rng_state(payload["torch_rng"].cpu())
    if str(device).startswith("cuda") and payload["cuda_rng"]:
        torch.cuda.set_rng_state_all([value.cpu() for value in payload["cuda_rng"]])
    return payload["epoch"], payload["state"]


def latest_epoch(directory, prefix="epoch-"):
    """Ambil checkpoint epoch terakhir, mengabaikan berkas sementara."""
    candidates = []
    for path in directory.glob(f"{prefix}*.pt"):
        suffix = path.stem.removeprefix(prefix)
        if suffix.isdecimal():
            candidates.append((int(suffix), path))
    return max(candidates, default=(0, None))
