# Lenovo ThinkEdge SE100 architecture

An operator opens the workspace through an SSH tunnel. A Unix socket connects that tunnel to the JT service. The application process runs in a systemd private network namespace. It reads originals, prepares cited observations and stores decisions on the SE100.

```mermaid
flowchart TB
    OWNER["Windows browser · operator"] -->|Originals, review, approval| SSH["SSH tunnel · 127.0.0.1:8090"]
    SSH --> SERVER
    subgraph SE100["Lenovo ThinkEdge SE100 · private network"]
        SERVER["JT workspace · Unix socket"] -->|Read evidence| AI["OpenVINO · OCR · speech"]
        AI -->|Cited observations| SERVER
        SERVER -->|Approved version and confirmed facts| RULES["JT rule engine"]
        SERVER -->|Originals and saved review entries| STORE[("Local storage")]
        RULES -->|Decisions, evidence links, history| STORE
    end
    classDef operator fill:#F8F9FB,color:#244E95,stroke:#244E95
    classDef service fill:#F8FAFC,color:#406783,stroke:#406783
    classDef archive fill:#FBFAF8,color:#956B24,stroke:#956B24
    class OWNER,SSH operator
    class SERVER,AI,RULES service
    class STORE archive
```

| Stage | Implementation |
| --- | --- |
| Service and isolation | [Local launcher](launch-workspace.sh) · [systemd service setup](install-se100-service.sh) |
| Documents, images and recordings | [OpenVINO adapter](app/adapters/local_ov.py) · [Media extraction](app/adapters/local_media.py) |
| Original files and draft case reviews | [Case intake](app/case_intake.py) · [Case-read jobs](app/case_read_jobs.py) |
| Approved decision and evidence history | [Approved execution](app/approved_execution.py) · [Local repository](app/storage/repository.py) |

Windows側で業務資料を登録し、原本と読み取り候補を照合します。担当者が確定した案件情報と責任者が承認した条件を使って判定します。SE100上の保存領域から、入力途中の案件を再開し、当時の原本と判定を追えます。

[English setup](README.md) · [日本語ガイド](README_ja.md) · [実機・配布前の検証結果](VERIFICATION.md)
