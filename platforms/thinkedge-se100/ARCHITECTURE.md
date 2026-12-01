# ThinkEdge SE100 architecture

[日本語](ARCHITECTURE_ja.md) · [English guide](README_en.md) · [Verification](VERIFICATION.md)

**Judgment Transfer `1.0.98-se100.20`.** The SE100 CPU processes originals and proposes decision conditions with evidence. Once a reviewer confirms the case facts and a responsible person approves a version of the conditions, the JT rule engine determines the next action or places the case on hold.

## Deployment and network path

```mermaid
flowchart TB
    B["Windows browser"] -->|"127.0.0.1:8090"| C["Windows OpenSSH"]
    subgraph HOST["Lenovo ThinkEdge SE100"]
        H["Host SSH server"]
        subgraph UNIT["JT service · private systemd network namespace"]
            W["Gunicorn / Flask"] -->|"Read originals"| R["OpenVINO CPU · text, OCR and speech"]
            W -->|"Approved conditions and confirmed facts"| E["Rule engine"]
        end
        D[("Originals, versions and decision history")]
        H -->|"Unix socket"| W
        W <-->|"Save and retrieve"| D
    end
    C -->|"SSH over the local network"| H
    classDef client fill:#F8F9FB,color:#244E95,stroke:#244E95
    classDef service fill:#F8FAFC,color:#406783,stroke:#406783
    classDef data fill:#FBFAF8,color:#956B24,stroke:#956B24
    class B,C client
    class H,W,R,E service
    class D data
```

Windows connects to the SE100 host’s SSH server, which forwards requests to `/run/jt-se100-workspace/jt.sock`. Systemd applies `PrivateNetwork=yes` to the JT service. The launcher checks that the service sees only the loopback interface, `lo`. With model files and dependencies prepared in advance, operation requires only the local Windows-to-SE100 connection. [Windows launcher](Open-SE100-JT.cmd) · [Service definition](install-se100-service.sh) · [Application launcher](launch-workspace.sh)

## Reading source material

| Material and per-file limits | Processing on the SE100 | Citation |
| --- | --- | --- |
| UTF-8 TXT, 1 MiB | Split original text into lines | Line |
| Selectable-text PDF, 1–10 pages, 5 MiB | Extract page text with pypdf. A scanned page can be submitted as PNG or JPEG | Page |
| PNG or JPEG, 2 MiB, 16 megapixels | Tesseract reads Japanese and English text. When installed, Qwen2.5-VL adds descriptions of visible graphics or highlights | Original image |
| MP4 with a video track, 60 seconds, 10 MiB | FFmpeg extracts frames and audio. OCR reads on-screen text and Whisper transcribes speech | Start and end times in the recording |

JT samples frames every three seconds and checks for scene changes four times per second, adding up to 12 frames. The vision-language model describes up to three frames. This allows short-lived instructions to be captured and checked by playing the cited interval. A local evidence review accepts up to 11,000 characters and 220 passages. [File admission](app/adapters/evidence.py) · [Frame selection, OCR and speech](app/adapters/local_media.py) · [Inference and evidence limits](app/adapters/local_ov.py)

## From evidence to a decision

1. **Prepare candidates.** When labels and values can be read directly from the source, JT uses that text. For language-model tasks, OpenVINO GenAI runs Qwen2.5-7B-Instruct INT4 on the CPU and requests structured output. JT checks its structure and resolves references against the source version and location. Vision-generated descriptions are identified as interpretations of the image. [Reading adapter](app/adapters/local_ov.py) · [Evidence resolution](app/adapters/source_locations.py)
2. **Confirm facts and approve conditions.** A case can include up to five originals. When values disagree, the reviewer can inspect both originals. When a procedure and a recording call for different actions under the same condition, JT blocks the automatic draft so a person can select the condition to apply. Approval is tied to the particular proposal and source versions. [Case confirmation](app/case_intake.py) · [Approval](app/responsible_approval.py) · [Source-conflict test](verify-source-conflict.py)
3. **Apply the approved version.** The engine evaluates approved conditions in priority order using confirmed facts and the starting state. An unknown at the priority being evaluated or conflicting actions at that priority sends the case to review. JT records the decision, matched rules and supporting evidence. This stage makes zero model calls. [Approved execution](app/approved_execution.py) · [Condition evaluation](app/core/models.py)

## Storage and comparison

The default data directory is `~/.local/share/jt-se100-workspace/`. JT stores originals in `blobs/` and workspace versions, unfinished case reviews, approvals and decisions in `state.json`. State updates use file locking and atomic replacement. Earlier decisions retain their original evidence. Replacing active material requires a fresh approval against the new version. [Storage](app/storage/repository.py) · [Saving and resuming a case](app/case_read_jobs.py) · [Source-revision test](verify-source-revision.py)

The before-and-after comparison checks that the cases, input data, execution settings and source versions are compatible. The service can answer “Why was Sam’s claim on hold?” and “How much did Sam claim?” directly from saved records. The physical SE100 returned the Japanese queries in 94 ms and 91 ms, respectively. These timings measure service responses for a saved comparison. Reading new material involves a separate processing path. [Comparison checks](app/comparison.py) · [Question handling](app/comparison_answer.py) · [Verification](VERIFICATION.md)
