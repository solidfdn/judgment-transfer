# SE100版JTを使う

[English](README-SE100-Workspace-EN.md) · [日本語トップ](README_ja.md) · [導入と更新](README-SE100-Application-JA.md)

## Windowsで開く

SE100が起動し、WindowsからそのSSHサービスに届くことを確認します。Windowsは同じLANにWi-Fiで参加できます。外部インターネット回線は不要です。Windows OpenSSHクライアントを用意し、配布物の `Open-SE100-JT.cmd` を置いたフォルダーのPowerShellで、下の2つの値を実機のアドレスとSSHユーザー名に置き換えます。

```powershell
$env:JT_SE100_HOST = 'se100-hostname-or-ip'
$env:JT_SE100_USER = 'your-ssh-user'
.\Open-SE100-JT.cmd
```

SSHでのログイン後、ブラウザに日本語のJTが開きます。接続中のPowerShellは開いたまま使います。閉じた場合は、同じフォルダーで上の3行を再実行してください。保存済みの業務を開くには、同じブラウザプロファイルと元の接続先を使います。[日本語で開く](http://localhost:8090/?lang=ja) · [Open in English](http://localhost:8090/?lang=en)

## 試用資料と保存済みの事例

「試用資料で始める」には「会議室の鍵返却」「請求書の承認回付」があります。それぞれ手順書、担当者の補足、試す案件を用意しています。日英の試用ZIPの「はじめに」は、ダウンロード元のJTへ戻るリンクを含みます。接続先が変わったら、その接続先で試用資料を取得します。「ヘルプ」から登録、承認、比較、保存した作業の再開手順を開けます。

「経費4件の判断を比較する」では、Google Cloud版で保存し、SE100に同梱した記録を開きます。「Samの保留の理由は」「Samの申請額はいくらですか？」などを入力すると、保存した判定や金額と原本への参照が返ります。比較件数の質問も記録から確認できます。新しい資料を読み取る際の推論とは処理経路が異なります。機内推論の待機は終了でき、接続が途切れた経路では質問を再送できます。「すべての事例を見る」から請求書回付、問い合わせ振分、経費の引継ぎ体験も開けます。

## ヘルプと音声入力

ヘルプの「JTに質問する」では、手順や判定について質問し、回答に付いた根拠を開けます。「条件を変えて判断を試す」では、試用案件の条件を変えて対応を確かめます。

担当者の説明欄と質問欄で「音声入力」を選び、言語を日本語または英語に設定します。録音を止めるとSE100内で文字起こしが行われます。表示された文は、説明の追加や質問の送信前に編集できます。録音は1回45秒までです。[音声モデルの準備](README-SE100-Application-JA.md#新規導入の準備)

## 自社の業務で使う

1. 業務で決めたいことを書き、手順書・録画・担当者の説明を登録して「業務を整理する」を実行します。
2. 条件案と例外を、原文・ページ・録画の該当時刻と照合します。手順書と録画の扱いが異なる場合は、どの条件を採用するかを担当者が選びます。
3. 担当者が内容を確認し、責任者がその版を承認します。新規案件の判定には承認済みの版を使います。
4. 「新しい案件を確認する」で、同じ案件の原本を10ファイルまで登録します。順番待ち・処理中の案件は、同じ作業画面を開き直して続きを確認できます。「この案件を確認する」で候補と原本を照合します。複数原本で値が異なる場合は双方を開き、確認できない値は空欄のまま確定します。必須情報を確認できない場合は判定が保留になります。
5. 案件名と入力途中の値はSE100に保存されます。「入力途中の内容をSE100に保存しました」の表示後、同じブラウザで案件を開き直せます。検証には確定済みの案件が使われ、検証開始後も未確定案件の原本を参照できます。
6. 担当者の期待結果と、JTの判定・根拠・保留理由を照合します。手順に補足が加わったら承認後に同じ案件で比較します。正式資料を差し替えたら条件案を確認し、再承認します。過去の判定で使用した版と当時の原本は履歴から参照できます。

| 資料 | 1ファイルの条件 |
| --- | --- |
| TXT | UTF-8、1 MiBまで |
| PDF | 暗号化されておらず、テキストを抽出できるPDF、1〜100ページ、5 MiBまで |
| PNG・JPEG | 2 MiB、1,600万画素まで |
| MP4 | 映像トラックがあり、60秒・10 MiBまで |

スキャンしたPDFから文字を抽出できない場合は、対象ページをPNGまたはJPEGで登録します。業務資料は30点・合計100 MiBまでです。案件資料は1案件10点・1回20 MiB、1業務で100案件・合計100 MiBまでです。長い規程の整理・条件案の作成は区間ごとに進みます。案件読取り1回の根拠は11,000文字・220箇所までです。画像内の文字にはOCR、録画には画面内の文字と時刻付きの音声認識を使います。抽出結果の解釈は原本と照合してください。

## 起動を確認する

SE100側で次を実行します。`health` は稼働版・モード・コード識別値を返します。`readiness` は保存領域とモデルファイルを確認し、テキスト・画像・録画の受付可否を返します。推論を含む機能検証は[導入ガイド](README-SE100-Application-JA.md)にあります。

```bash
systemctl status jt-se100-workspace --no-pager
curl -fsS --unix-socket /run/jt-se100-workspace/jt.sock http://localhost/api/v1/health
curl -fsS --unix-socket /run/jt-se100-workspace/jt.sock http://localhost/api/v1/readiness
```

起動時に有効なサービスは、SE100が再起動すると自動で立ち上がります。一時サービスで運用していた場合は、**実際のアプリ配置先**に移動して次を実行し、Windowsの接続を戻します。更新を重ねたSE100では、配置先に初回導入時の版名が残ることがあります。

```bash
test -f ./launch-workspace.sh &&
  { systemctl is-active --quiet jt-se100-workspace || sudo systemd-run \
      --unit=jt-se100-workspace --collect --property=PrivateNetwork=yes \
      --property=RuntimeDirectory=jt-se100-workspace --property=RuntimeDirectoryMode=0700 \
      --uid="$(id -un)" /usr/bin/bash "$PWD/launch-workspace.sh"; }
```

<a id="backup"></a>

## バックアップと復元

既定の保存先は `~/.local/share/jt-se100-workspace` です。原本・承認・判定履歴と、署名済みブラウザCookieを検証する鍵が含まれます。Cookieはブラウザ側にあります。バックアップは原本と同じ取扱区分で保管してください。独自の `JT_DATA` を設定している場合は、下記の保存先にサービスが実際に使用するパスを指定します。

利用者の作業完了後、**稼働中の標準サービス**のアプリ配置先を `systemctl show jt-se100-workspace -p ExecStart --no-pager` で確認します。次のブロックをSE100で実行すると、サービスを停止してバックアップを作成します。

```bash
(
  set -eu
  umask 077
  data="${JT_DATA:-$HOME/.local/share/jt-se100-workspace}"
  backup_dir="$HOME/jt-se100-backups"
  test -d "$data"
  sudo systemctl stop jt-se100-workspace
  mkdir -p -m 700 "$backup_dir"
  cd "$backup_dir"
  archive="$(mktemp jt-workspace-$(date +%Y%m%d-%H%M%S)-XXXXXX.tar.gz)"
  tar -C "$data" -czf "$archive" .
  sha256sum "$archive" > "$archive.sha256"
  sha256sum -c "$archive.sha256"
)
```

停止中のサービスを再開します。常設サービスでは `sudo systemctl start jt-se100-workspace` を、一時サービスでは上の「起動を確認する」の起動コマンドを元の配置先で実行します。別の安全な保管先に、アーカイブと対応する `.sha256` の両方を保存します。

交換機では同じアプリ版とモデルを用意し、同じユーザーで復元します。保管先で `sha256sum -c アーカイブ名.tar.gz.sha256` を実行し、サービス停止中にアーカイブを新しい空ディレクトリへ展開します。既存の保存先を退避し、復元したディレクトリをサービスの保存先に配置します。起動後、元のWindowsブラウザプロファイル・同じURLから業務一覧、承認履歴、判定、当時の原本を照合します。
