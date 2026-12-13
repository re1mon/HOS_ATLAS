from __future__ import annotations

import argparse
import json
import os
import subprocess
import threading
import time
import uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
from urllib.request import urlopen


JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()


def source_path(source: dict) -> Path:
    for key in ("filePath", "fileURL", "thumbnailPath"):
        candidate = str(source.get(key, ""))
        if candidate.startswith("file://"):
            parsed = urlparse(candidate)
            candidate = unquote(parsed.path.lstrip("/")) if parsed.path else candidate
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    return Path(str(source.get("filePath", "")))


def cleanup_orphaned_eagle_cache(project: Path, incoming_paths: list[Path] | None = None) -> int:
    cache_root = project / "eagle_on_demand" / "cache"
    json_root = project / "eagle_on_demand" / "json"
    removed = 0
    incoming_by_hash = {}
    if incoming_paths:
        from .image_metrics import sha256_file
        for path in incoming_paths:
            if path.is_file():
                try:
                    incoming_by_hash[sha256_file(path)] = path
                except OSError:
                    continue
    if not cache_root.is_dir():
        return removed
    for cache_file in cache_root.glob("*.json"):
        try:
            record = json.loads(cache_file.read_text(encoding="utf-8"))
            source = Path(str(record.get("image_path", "")))
            if source.is_file():
                continue
            moved_path = incoming_by_hash.get(record.get("image_sha256"))
            if moved_path:
                record["image_path"] = str(moved_path)
                cache_file.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                image_id = str(record.get("image_id", ""))
                if image_id:
                    json_file = json_root / f"{image_id}.json"
                    if json_file.exists():
                        moved_record = json.loads(json_file.read_text(encoding="utf-8"))
                        moved_record["image_path"] = str(moved_path)
                        json_file.write_text(json.dumps(moved_record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                continue
            cache_file.unlink()
            image_id = str(record.get("image_id", ""))
            if image_id:
                json_file = json_root / f"{image_id}.json"
                if json_file.exists():
                    json_file.unlink()
            removed += 1
        except (OSError, ValueError, TypeError):
            continue
    return removed


class AtlasHandler(SimpleHTTPRequestHandler):
    def _data_root(self, value: str | None = None) -> Path:
        if value:
            root = Path(value)
        else:
            config = self.server.project_root / "output" / "atlas_eagle_config.json"  # type: ignore[attr-defined]
            configured = ""
            if config.exists():
                try:
                    configured = str(json.loads(config.read_text(encoding="utf-8")).get("data_root", ""))
                except (OSError, ValueError, TypeError):
                    configured = ""
            sibling_data = self.server.project_root.parent / "data_folder"  # type: ignore[attr-defined]
            root = Path(configured) if configured else (sibling_data if sibling_data.is_dir() else self.server.project_root / "output")  # type: ignore[attr-defined]
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _persist_job(self, job: dict) -> None:
        destination = self._data_root(job.get("data_root")) / "atlas_eagle_job_state.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        state = {key: value for key, value in job.items() if key not in {"items"}}
        state["updated_epoch"] = time.time()
        destination.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def _json_response(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _payload(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_POST(self) -> None:
        routes = {
            "/api/save-tagger-feedback": "atlas_tagger_feedback.json",
            "/api/save-review-corrections": "atlas_review_corrections.json",
            "/api/save-tag-validation": "atlas_tag_review.json",
        }
        if self.path == "/api/eagle/preview-tags":
            self._preview_eagle_tags()
            return
        if self.path == "/api/eagle/analyze-preview":
            self._analyze_eagle_tags()
            return
        if self.path == "/api/eagle/start-job":
            self._start_eagle_job()
            return
        if self.path == "/api/eagle/config":
            try:
                payload = self._payload()
                data_root = str(payload.get("data_root", "")).strip()
                destination = self.server.project_root / "output" / "atlas_eagle_config.json"  # type: ignore[attr-defined]
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(json.dumps({"data_root": data_root}, indent=2) + "\n", encoding="utf-8")
                self._json_response({"saved": True, "data_root": data_root})
            except Exception as exc:
                self._json_response({"saved": False, "error": str(exc)}, 400)
            return
        if self.path == "/api/eagle/clear-cache":
            self._clear_eagle_cache()
            return
        if self.path.startswith("/api/eagle/job/") and self.path.endswith("/cancel"):
            self._cancel_job(self.path.split("/")[-2])
            return
        if self.path == "/api/eagle/apply-log":
            self._save_apply_log()
            return
        if self.path == "/api/shutdown":
            self._shutdown_engine()
            return
        if self.path not in routes:
            self.send_error(404)
            return
        try:
            destination = self.server.project_root / "output" / routes[self.path]  # type: ignore[attr-defined]
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(json.dumps(self._payload(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            self._json_response({"saved": True, "path": str(destination)})
        except Exception as exc:
            self._json_response({"saved": False, "error": str(exc)}, 400)

    def _save_apply_log(self) -> None:
        try:
            payload = self._payload()
            destination = self._data_root(payload.get("data_root")) / "atlas_eagle_apply_log.json"
            history = json.loads(destination.read_text(encoding="utf-8")) if destination.exists() else []
            if not isinstance(history, list):
                history = []
            history.append(payload)
            destination.write_text(json.dumps(history, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            self._json_response({"saved": True, "entries": len(history)})
        except Exception as exc:
            self._json_response({"saved": False, "error": str(exc)}, 400)

    def _clear_eagle_cache(self) -> None:
        try:
            payload = self._payload()
            data_root = self._data_root(payload.get("data_root"))
            removed = 0
            for relative in ("eagle_on_demand/cache", "eagle_on_demand/json"):
                directory = data_root / relative
                if not directory.is_dir():
                    continue
                for path in directory.glob("*.json"):
                    path.unlink()
                    removed += 1
            self._json_response({"cleared": True, "removed": removed, "data_root": str(data_root)})
        except Exception as exc:
            self._json_response({"cleared": False, "error": str(exc)}, 400)

    def _shutdown_engine(self) -> None:
        with JOBS_LOCK:
            active = [job for job in JOBS.values() if job.get("status") in {"queued", "running"}]
        if active:
            self._json_response({"stopped": False, "error": "Pause the active job before stopping the engine"}, 409)
            return
        self._json_response({"stopped": True})
        threading.Thread(target=self.server.shutdown, daemon=True).start()

    def do_GET(self) -> None:
        if self.path == "/api/health":
            self._json_response({"ready": True, "service": "HOS ATLAS local engine", "model": "qwen2.5vl:3b"})
            return
        if self.path == "/api/eagle/config":
            destination = self.server.project_root / "output" / "atlas_eagle_config.json"  # type: ignore[attr-defined]
            if destination.exists():
                self._json_response(json.loads(destination.read_text(encoding="utf-8")))
            else:
                self._json_response({"data_root": ""})
            return
        if self.path.startswith("/api/eagle/latest-job"):
            query = parse_qs(urlparse(self.path).query)
            self._latest_job(query.get("data_root", [None])[0])
            return
        if self.path.startswith("/api/eagle/job/"):
            self._job_status(self.path.rsplit("/", 1)[-1])
            return
        super().do_GET()

    def _start_eagle_job(self) -> None:
        try:
            payload = self._payload()
            items = payload.get("items", [])
            if not isinstance(items, list) or not items:
                self._json_response({"started": False, "error": "No Eagle items were supplied for analysis"}, 400)
                return
            data_root = payload.get("data_root") or str(self.server.project_root / "output")  # type: ignore[attr-defined]
            incoming_paths = [source_path(item) for item in items]
            cleanup_count = cleanup_orphaned_eagle_cache(self._data_root(data_root), incoming_paths)
            job_id = uuid.uuid4().hex[:12]
            job = {"id": job_id, "status": "queued", "total": len(items), "completed": 0, "analyzed": 0, "failed": 0, "unreadable": 0, "current": "", "items": [], "source_items": items, "model": payload.get("model", "qwen2.5vl:3b"), "model_status": "idle", "data_root": data_root, "error": "", "cancel_requested": False, "orphaned_cache_removed": cleanup_count}
            with JOBS_LOCK:
                JOBS[job_id] = job
                self._persist_job(job)
            thread = threading.Thread(target=self._run_eagle_job, args=(job_id, payload), daemon=True)
            thread.start()
            self._json_response({"started": True, "job_id": job_id, "total": job["total"], "orphaned_cache_removed": cleanup_count})
        except Exception as exc:
            self._json_response({"started": False, "error": str(exc)}, 400)

    def _job_status(self, job_id: str) -> None:
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if not job:
                self._json_response({"found": False, "error": "Job not found"}, 404)
                return
            payload = dict(job)
            payload["found"] = True
        self._json_response(payload)

    def _cancel_job(self, job_id: str) -> None:
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if not job:
                self._json_response({"cancelled": False, "error": "Job not found"}, 404)
                return
            if job.get("status") in {"completed", "failed", "paused"}:
                self._json_response({"cancelled": False, "status": job.get("status")})
                return
            job["cancel_requested"] = True
            self._persist_job(job)
        self._json_response({"cancelled": True, "status": "cancelling"})

    def _latest_job(self, data_root: str | None = None) -> None:
        with JOBS_LOCK:
            jobs = list(JOBS.values())
        if jobs:
            latest = max(jobs, key=lambda job: job.get("id", ""))
            self._json_response({"found": True, **{key: value for key, value in latest.items() if key != "items"}})
            return
        state_path = self._data_root(data_root) / "atlas_eagle_job_state.json"
        if state_path.exists():
            self._json_response({"found": True, **json.loads(state_path.read_text(encoding="utf-8"))})
        else:
            self._json_response({"found": False})

    def _run_eagle_job(self, job_id: str, payload: dict) -> None:
        started_process = None
        try:
            project = self.server.project_root  # type: ignore[attr-defined]
            from .backends import OllamaBackend
            from .run_lab import build_record, cache_path
            from .prompt import BALANCED_PROMPT, BALANCED_PROMPT_VERSION
            from .tag_export import _label_map
            from .tagging import default_vocabulary
            from .tagging import add_face_contrast_tag
            from .technical import measure
            output_root = self._data_root(payload.get("data_root")) / "eagle_on_demand"
            model_name = payload.get("model", "qwen2.5vl:3b")
            cache_model_name = f"ollama:{model_name}"
            needs_model = False
            for source in payload.get("items", []):
                candidate = source_path(source)
                if candidate.is_file():
                    try:
                        from .image_metrics import sha256_file
                        if not cache_path(output_root, sha256_file(candidate), cache_model_name, BALANCED_PROMPT_VERSION).exists():
                            needs_model = True
                            break
                    except OSError:
                        needs_model = True
                        break
            runtime = project / "third_party" / "ollama" / "ollama.exe"
            env = os.environ.copy()
            env.update({"OLLAMA_MODELS": str(project / "models"), "OLLAMA_HOST": "127.0.0.1:11434", "USERPROFILE": str(project / "config" / "ollama_home"), "TEMP": str(project / "temp"), "TMP": str(project / "temp")})
            with JOBS_LOCK:
                JOBS[job_id]["model_status"] = "checking"
                self._persist_job(JOBS[job_id])
            if not needs_model:
                with JOBS_LOCK:
                    JOBS[job_id]["model_status"] = "not-needed"
                    self._persist_job(JOBS[job_id])
            else:
                try:
                    with urlopen("http://127.0.0.1:11434/api/tags", timeout=1):
                        with JOBS_LOCK:
                            JOBS[job_id]["model_status"] = "ready"
                            self._persist_job(JOBS[job_id])
                except Exception:
                    with JOBS_LOCK:
                        JOBS[job_id]["model_status"] = "starting"
                        self._persist_job(JOBS[job_id])
                    started_process = subprocess.Popen([str(runtime), "serve"], cwd=str(project), env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    for _ in range(20):
                        time.sleep(0.5)
                        try:
                            with urlopen("http://127.0.0.1:11434/api/tags", timeout=1):
                                with JOBS_LOCK:
                                    JOBS[job_id]["model_status"] = "ready"
                                    self._persist_job(JOBS[job_id])
                                break
                        except Exception:
                            continue
            backend = OllamaBackend(model_name)
            label_map = _label_map()
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "running"
                self._persist_job(JOBS[job_id])
            for source in payload.get("items", []):
                with JOBS_LOCK:
                    if JOBS[job_id].get("cancel_requested"):
                        JOBS[job_id]["status"] = "paused"
                        JOBS[job_id]["current"] = ""
                        self._persist_job(JOBS[job_id])
                        return
                    JOBS[job_id]["current"] = source.get("name", "")
                    self._persist_job(JOBS[job_id])
                path = source_path(source)
                if not path.is_file():
                    result = {"id": source.get("id"), "name": source.get("name", path.name), "thumbnailPath": source.get("thumbnailPath", ""), "thumbnailURL": source.get("thumbnailURL", ""), "analysis_available": False, "error": "Eagle file path is not readable", "proposed_tags": [], "existing_tags": source.get("tags", [])}
                else:
                    try:
                        record = build_record(path, output_root, backend, use_cache=True, prompt_text=BALANCED_PROMPT, prompt_version=BALANCED_PROMPT_VERSION)
                        tags = add_face_contrast_tag(record.tags, measure(path).get("face_lighting", {}))
                        proposed = [{"category": category, "id": term, "label": label_map.get((category, term), term.replace("-", " ").title())} for category, values in sorted(tags.items()) for term in values]
                        replace_tags = [term["label"] for category in tags for term in default_vocabulary().get("categories", {}).get(category, {}).get("terms", [])]
                        result = {"id": source.get("id"), "name": source.get("name") or path.name, "thumbnailPath": source.get("thumbnailPath", ""), "thumbnailURL": source.get("thumbnailURL", ""), "existing_tags": source.get("tags", []), "analysis_available": True, "proposed_tags": proposed, "replace_tags": replace_tags, "processing_seconds": record.processing_seconds, "reason": "Analyzed by local ATLAS engine"}
                    except Exception as exc:
                        result = {"id": source.get("id"), "name": source.get("name") or path.name, "thumbnailPath": source.get("thumbnailPath", ""), "thumbnailURL": source.get("thumbnailURL", ""), "analysis_available": False, "error": f"{type(exc).__name__}: {exc}", "proposed_tags": [], "existing_tags": source.get("tags", [])}
                with JOBS_LOCK:
                    JOBS[job_id]["items"].append(result)
                    JOBS[job_id]["completed"] += 1
                    if result.get("analysis_available"):
                        JOBS[job_id]["analyzed"] += 1
                    elif result.get("error") == "Eagle file path is not readable":
                        JOBS[job_id]["unreadable"] += 1
                    else:
                        JOBS[job_id]["failed"] += 1
                    self._persist_job(JOBS[job_id])
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "completed"
                JOBS[job_id]["current"] = ""
                self._persist_job(JOBS[job_id])
        except Exception as exc:
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "failed"
                JOBS[job_id]["error"] = f"{type(exc).__name__}: {exc}"
                self._persist_job(JOBS[job_id])
        finally:
            if started_process is not None:
                started_process.terminate()
                try:
                    started_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    started_process.kill()

    def _preview_eagle_tags(self) -> None:
        try:
            manifest_path = self.server.project_root / "output" / "atlas_tag_manifest.json"  # type: ignore[attr-defined]
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            by_path = {str(Path(item["image_path"]).resolve()).lower(): item for item in manifest.get("items", [])}
            by_name = {item["filename"].lower(): item for item in manifest.get("items", [])}
            results = []
            for source in self._payload().get("items", []):
                path = str(source.get("filePath", ""))
                match = by_path.get(str(Path(path).resolve()).lower()) or by_name.get(Path(path).name.lower())
                results.append({"id": source.get("id"), "name": source.get("name") or Path(path).name, "thumbnailPath": source.get("thumbnailPath", ""), "thumbnailURL": source.get("thumbnailURL", ""), "existing_tags": source.get("tags", []), "analysis_available": bool(match), "proposed_tags": match.get("tags", []) if match else [], "reason": "Current ATLAS analysis found" if match else "Image has not been analyzed by this ATLAS database"})
            self._json_response({"preview": True, "write_enabled": False, "items": results})
        except Exception as exc:
            self._json_response({"preview": False, "error": str(exc)}, 400)

    def _analyze_eagle_tags(self) -> None:
        started_process = None
        try:
            payload = self._payload()
            project = self.server.project_root  # type: ignore[attr-defined]
            from .backends import OllamaBackend
            from .run_lab import build_record
            from .prompt import BALANCED_PROMPT, BALANCED_PROMPT_VERSION
            from .tag_export import _label_map
            from .tagging import default_vocabulary
            from .tagging import add_face_contrast_tag
            from .technical import measure

            runtime = project / "third_party" / "ollama" / "ollama.exe"
            env = os.environ.copy()
            env.update({"OLLAMA_MODELS": str(project / "models"), "OLLAMA_HOST": "127.0.0.1:11434", "USERPROFILE": str(project / "config" / "ollama_home"), "TEMP": str(project / "temp"), "TMP": str(project / "temp")})
            try:
                with urlopen("http://127.0.0.1:11434/api/tags", timeout=1):
                    pass
            except Exception:
                started_process = subprocess.Popen([str(runtime), "serve"], cwd=str(project), env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                for _ in range(20):
                    time.sleep(0.5)
                    try:
                        with urlopen("http://127.0.0.1:11434/api/tags", timeout=1):
                            break
                    except Exception:
                        continue
            backend = OllamaBackend(payload.get("model", "qwen2.5vl:3b"))
            output_root = project / "output" / "eagle_on_demand"
            label_map = _label_map()
            results = []
            for source in payload.get("items", []):
                path = Path(str(source.get("filePath", "")))
                if not path.is_file():
                    results.append({"id": source.get("id"), "name": source.get("name", path.name), "thumbnailPath": source.get("thumbnailPath", ""), "thumbnailURL": source.get("thumbnailURL", ""), "analysis_available": False, "error": "Eagle file path is not readable"})
                    continue
                record = build_record(path, output_root, backend, use_cache=True, prompt_text=BALANCED_PROMPT, prompt_version=BALANCED_PROMPT_VERSION)
                tags = add_face_contrast_tag(record.tags, measure(path).get("face_lighting", {}))
                proposed = [{"category": category, "id": term, "label": label_map.get((category, term), term.replace("-", " ").title())} for category, values in sorted(tags.items()) for term in values]
                replace_tags = [term["label"] for category in tags for term in default_vocabulary().get("categories", {}).get(category, {}).get("terms", [])]
                results.append({"id": source.get("id"), "name": source.get("name") or path.name, "thumbnailPath": source.get("thumbnailPath", ""), "thumbnailURL": source.get("thumbnailURL", ""), "existing_tags": source.get("tags", []), "analysis_available": True, "proposed_tags": proposed, "replace_tags": replace_tags, "processing_seconds": record.processing_seconds, "reason": "Analyzed by local ATLAS engine"})
            self._json_response({"preview": True, "write_enabled": False, "items": results})
        except Exception as exc:
            self._json_response({"preview": False, "error": str(exc)}, 400)
        finally:
            if started_process is not None:
                started_process.terminate()
                try:
                    started_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    started_process.kill()


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the local HOS ATLAS review and Eagle bridge")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18765)
    args = parser.parse_args()
    root = args.root.resolve()
    handler = lambda *a, **kw: AtlasHandler(*a, directory=str(root), **kw)
    server = ThreadingHTTPServer((args.host, args.port), handler)
    server.project_root = root  # type: ignore[attr-defined]
    print(f"HOS ATLAS bridge: http://{args.host}:{args.port}/output/ATLAS_TAGGER_REVIEW.html")
    print("Press Ctrl+C to stop. Project-local writes go to output/.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
