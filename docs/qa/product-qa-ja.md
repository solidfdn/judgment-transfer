# Judgment Transfer｜製品Q&A

[English](product-qa-en.md) · [日本語](product-qa-ja.md)

JTの操作、承認した条件の使い方、判断結果の確かめ方を260問にまとめました。質問を選ぶと、JTで回答と根拠を確認できます。

[JTで質問をテーマから探す](https://judgment-transfer-unql76xapq-an.a.run.app/help/questions?lang=ja) · [JTに質問する](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja#ask-jt)

## 目次

- [JTでできることと活用例](#basics) (5)
- [業務を始める・保存した作業を再開する](#workspace) (22)
- [資料を登録して根拠を確かめる](#materials) (28)
- [判断条件を作って試す](#rules) (15)
- [判断条件を承認して適用する](#approvals) (20)
- [判断を引き継ぐ・過去の案件を比較する](#handover) (18)
- [領収書と申請内容を照合する](#expense-rules) (9)
- [経費申請4件の判断を比較する](#expense-four) (38)
- [追加の経費申請2件で条件を試す](#expense-holdout) (21)
- [鍵の返却手順と記録を確認する](#keys) (20)
- [請求書を回付する・業務委託料を照合する](#invoices) (30)
- [検証結果・所要時間・費用を確かめる](#evidence) (20)
- [JTの稼働環境・データ・予算を管理する](#deployment) (14)
<a id="jury"></a>

<a id="basics"></a>

## JTでできることと活用例

<a id="q02"></a>

### [Q02 · JTは、誰のどんな判断を引き継ぐための仕組みですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q02#ask-jt)

手順書だけでは決められず、後任が経験者に聞いていた判断を引き継ぐための仕組みです。業務担当者が「どの条件なら例外を認めるか」を説明し、Geminiが条件案にまとめます。指定された承認者がその版を承認すると、JTは確認済みの案件情報に適用します。経費の支出を承認するのは上長です。

**根拠** [承認された版を案件に適用する仕組み](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f9fe649b7fc00a4c7f4395b89e982cde?lang=ja&answer=Q02)

<a id="q04"></a>

### [Q04 · 文書に答えるAIや既存のルールエンジンに、JTは何を加えますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q04#ask-jt)

経験者が例外の扱いを説明した結果、後任がどの案件を先に進められるようになったかを検証できます。後任は根拠の原文と人が承認した版を開き、同じ案件に説明前後の条件を適用できます。どの判断が変わり、どこに人の確認が残るかが分かります。

**根拠** [承認された版を案件に適用する仕組み](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f9fe649b7fc00a4c7f4395b89e982cde?lang=ja&answer=Q04)

<a id="q21"></a>

### [Q21 · 経費精算以外では、どのような仕事に使えますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q21#ask-jt)

業務委託者の請求書を契約書の報酬額と突き合わせ、月の途中で開始した初月分を確認しました。担当者が暦日による日割りを承認すると、一致した請求は仕訳案の確認に進みました。もう1件は計算額33,333円に対して請求額34,000円で、差額667円があるため担当者の確認待ちになりました。

90,000円 × 15日 ÷ 30日 ＝ 45,000円

**根拠** [業務委託の請求照合の実演](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4fcd1bdfd6d30914e4738cee984b734e?lang=ja&answer=Q21)

<a id="q22"></a>

### [Q22 · 別の部署が、自分たちの業務で試すには何が必要ですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q22#ask-jt)

繰り返し発生する判断を一つ選び、原資料、数件の案件、条件を説明できる業務担当者をそろえます。業務ごとの確認項目と許される処理を定め、共通のルールエンジンで試します。公開版には、請求書を経理の承認に回せるかを試す資料一式があります。

**根拠** [質問と回答 · Q22](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/69f7734c0552a6c3caef9df8c0b23cfb?lang=ja&answer=Q22)

<a id="q24"></a>

### [Q24 · どのような現場で試し、導入効果を何で測りますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q24#ask-jt)

同じ例外が起きるたびに特定の経験者に確認している業務チームから始めます。条件を作る際に使わなかった案件を後任に任せ、事前に合意した判定と照合します。不要な照会だけでなく、誤って先に進めた件数、後任の確認時間、経験者の説明にかかった時間も測ります。

**根拠** [質問と回答 · Q24](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e97a8fc230f47baba91d0389d7b31b85?lang=ja&answer=Q24)

<a id="workspace"></a>

## 業務を始める・保存した作業を再開する

<a id="g01"></a>

### [G01 · 自分の資料で新しい業務を試すには、どこから始めますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G01#ask-jt)

作業画面に判断したいことを書き、「ファイルを追加する」で手順書を登録し、「業務を整理する」を選びます。根拠と質問を確認して「案件を試す準備をする」に進みます。条件案を確認し、指定した業務責任者へ承認リンクを送ってから案件を試します。

**根拠** [自分の資料で試す](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/1a59188ec3461235263aa1248e254da7?lang=ja&answer=G01)

<a id="g02"></a>

### [G02 · 作業画面を閉じた後、処理中の依頼や確定済みの記録を開くには？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G02#ask-jt)

資料整理の処理中は受付時のリンクを開きます。同じブラウザで「保存した作業を再開する」を選ぶと続きを開けます。過去の個々の検証は「保存した検証」、確定した記録と根拠は「判断の履歴」で確認できます。

**根拠** [作業を再開する](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bcfdd21881a7d25fd618447e4386ffd8?lang=ja&answer=G02)

<a id="g08"></a>

### [G08 · 手元に資料がなくても試せるスターターキットはありますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G08#ask-jt)

「請求書の承認回付」と「会議室の鍵返却」があります。それぞれ手順書、案件、担当者の説明がそろっています。操作ガイドの「スターターキット」から選べます。

**根拠** [スターターキットの案内](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/48d3cf71794f22ac43371ae327c3c588?lang=ja&answer=G08)

<a id="q03"></a>

### [Q03 · Geminiがその場で資料を読む操作と、保存済みの結果を確認する操作はどれですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q03#ask-jt)

作業画面で規程と申請・領収書のPDFを登録し、「業務を整理する」を選ぶと、Geminiが新たに資料を読み、質問とその根拠を示します。「経費4件の判断を比較する」では、保存済みの判定とその元になった資料を確認できます。業務委託の請求照合の動画は、別のローカル環境での操作を収録したものです。

**根拠** [各実演の確認方法](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bc797e6cdfa0c010ed73df2c1150d5ab?lang=ja&answer=Q03)

<a id="k097"></a>

### [K097 · 初めてJTを使うとき何を業務目的に書けばよいですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K097#ask-jt)

「自分の業務で始める」で、誰が何を決め、どこで次の担当に渡すかを書きます。たとえば「経理受付が請求書を責任者へ回してよいか」。試行には練習用資料、または利用を許可された資料を使います。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d7464945998694bce2dddc6bdc2c0638?lang=ja&answer=K097)

<a id="k098"></a>

### [K098 · TXTとPDFの容量やページ数に上限はありますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K098#ask-jt)

業務の根拠資料は合計5ファイル・20 MiB。TXTは1 MiB、文字情報を含むPDFは5 MiB・10ページ、PNG・JPEGは2 MiB、MP4は10 MiB・60秒までです。入力欄の担当者説明も1ファイルに数えます。 案件ファイルは案件欄から1点ずつ読み取ります。案件ファイルは業務資料の枠とは別に、1作業スペースで40ファイル、合計20 MiBまでです。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/5e3c17e55c02b38c8e2f50b412168841?lang=ja&answer=K098)

<a id="k099"></a>

### [K099 · 「業務を整理する」の後はどう進めますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K099#ask-jt)

「業務を整理する」を選び、受付番号を確認します。受付済みや処理中の間は、その依頼を再送せず、画面に表示された再開リンクを保存できます。必要なら画面を閉じ、同じブラウザで開き直してください。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/72aeef3bb88065e6f96539b2288fbb44?lang=ja&answer=K099)

<a id="k100"></a>

### [K100 · 整理結果の引用から原文を確認するには？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K100#ask-jt)

結果を開き、引用を選んで手順書の該当行、PDFのページ、録画の箇所を確かめます。資料から確認できない項目は、担当者の説明を追加するか、未確認のまま残します。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6b9acd39a686974d7ba0ed460a84551a?lang=ja&answer=K100)

<a id="k101"></a>

### [K101 · 担当者が条件案を承認に回す前に何を確認しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K101#ask-jt)

案件で使う事実、対応の分岐、保留時に何を誰に渡すかを原文と照合します。受け手の作業が始まる地点で案件の試行が終わる場合は、終了条件に記録します。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/93a84cdc9810890b049b5d33e4cc5cff?lang=ja&answer=K101)

<a id="k102"></a>

### [K102 · 責任者はどの画面で承認しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K102#ask-jt)

担当者は「確認を記録して承認リンクを作成」。責任者は自身の端末か別のブラウザプロファイルでリンクを開き、指名された氏名、条件、根拠を確認して承認します。練習で両方を試す場合も、通常のウィンドウとプライベートウィンドウなど、セッションを分けます。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7bf24e0c359781e0f12b9bb838241340?lang=ja&answer=K102)

<a id="k103"></a>

### [K103 · 資料を訂正した後の承認依頼はどう更新しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K103#ask-jt)

元の作業画面で「承認状況を確認する」を選びます。承認依頼後に資料や条件を訂正した場合は、更新した下書きで承認を依頼し直してください。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ca9c38a37cb70b598e96074ee28aa4f3?lang=ja&answer=K103)

<a id="k104"></a>

### [K104 · 元の手順で案件を試すには何を先に登録しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K104#ask-jt)

初回の承認後、案件を読み取るか、事実を手入力します。資料と読取結果を照合して保存し、比較する案件を選んで「元の手順で試す」を実行します。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d3abcec45ba9077f49230554f7a8eba3?lang=ja&answer=K104)

<a id="k105"></a>

### [K105 · 補足の効果を同じ案件で比べる手順は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K105#ask-jt)

担当者の補足から判断条件案を作り、対象条件・根拠・次の担当を確認して承認します。「補足した条件で同じ案件を試す」で、元と同じ案件と開始状態を使います。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/53ab30529dee350304d0917f143816f0?lang=ja&answer=K105)

<a id="k106"></a>

### [K106 · 比較結果で次の担当を確認するには？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K106#ask-jt)

結果の案件を開き、何が変わったかと、変化を支える原文を確認します。保留や引継ぎは、誰が何を確かめるかまで読みます。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/cc508d01a1f9673e9ea73bb533a2d883?lang=ja&answer=K106)

<a id="k107"></a>

### [K107 · 未知の案件について自分の判断を先に記録できますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K107#ask-jt)

「新しい案件で確かめる」で事実、想定する対応と理由を入力します。承認済みの条件を適用し、自分の判断との一致・相違を確認します。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/29d1726f451f83e3da41caef9f323b9d?lang=ja&answer=K107)

<a id="k108"></a>

### [K108 · 別の端末から元の作業を開けない理由は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K108#ask-jt)

再開は作業を作ったブラウザのセッションにひも付きます。別のプロファイル、消去済みCookie、プライベートウィンドウを閉じた後は元の作業を開けないことがあります。責任者が開く承認リンクは、担当者の再開リンクと別です。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6a9c77af67f80d6800f2b6006784e049?lang=ja&answer=K108)

<a id="k109"></a>

### [K109 · 保存した結果をJSONで持ち帰る方法は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K109#ask-jt)

結果タブで案件と根拠を確認し、必要なら責任者名とメモを添えて確定します。ダウンロードした結果JSONは「保存した結果を開く」で閲覧できます。書き出し前に、共有先が閲覧できる情報か確認してください。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/85a112c183bc3ccd11a18065fcce0652?lang=ja&answer=K109)

<a id="k110"></a>

### [K110 · スキャンPDFから文字が読めないときは？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K110#ask-jt)

上限と拡張子を確認します。PDFは原文の文字を選択できる形式にしてください。画像や動画で根拠が確かめられない場合は、該当箇所の文字起こしや担当者の説明をTXTで追加します。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7e7fdb2cee88a98600cf40b2fefa26a2?lang=ja&answer=K110)

<a id="k111"></a>

### [K111 · 資料整理が長時間「処理中」のときは？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K111#ask-jt)

再開リンクから同じ依頼を開きます。完了なら保存結果を閲覧し、再試行が表示された場合はそのボタンで進めます。未処理分だけを続けられる操作が表示されるときは、その操作を使います。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/72b5bd40333792180afebc38336b86fe?lang=ja&answer=K111)

<a id="k112"></a>

### [K112 · 承認リンクを開けない場合は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K112#ask-jt)

依頼を作ったセッションとは別のブラウザプロファイルを使い、リンクが最新か確認します。資料や案を変更した場合は担当者が新しい承認リンクを作ります。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/8499bfb61a00e8f482fbfe67ecd2c488?lang=ja&answer=K112)

<a id="k113"></a>

### [K113 · 同じ判断に戻り続ける場合は何を見直しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K113#ask-jt)

比較する前後の実行を完了し、案件、初期状態、元の資料が同じか確かめます。判断が循環した場合は、実際に判断を終える地点と、次の判断で変わる情報を条件案で見直します。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/feabb3c0fe97b9635a70cc8e6fab0408?lang=ja&answer=K113)

<a id="k114"></a>

### [K114 · AI利用枠に達しても保存結果を開けますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K114#ask-jt)

追加のAI処理が受け付けられない場合も、保存した結果を閲覧できます。管理者に、画面・何をしたか・受付番号または技術情報のリクエストIDを知らせます。機密の原本を添えずに状況を伝えてください。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4768012e19d28e870b13fc6fd3168088?lang=ja&answer=K114)

<a id="materials"></a>

## 資料を登録して根拠を確かめる

<a id="q05"></a>

### [Q05 · どのような資料を登録できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q05#ask-jt)

テキスト、文字を選択できるPDF、画像、短い動画を登録できます。業務資料は最大5ファイル、合計20 MiBです。PDFは10ページまで、MP4動画は60秒までです。画像だけのスキャンPDFは、該当ページをPNGまたはJPEGにして登録します。

**根拠** [ファイル形式別の根拠](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/97d738f4d50174223b37420cbe76fad2?lang=ja&answer=Q05)

<a id="q08"></a>

### [Q08 · 引用先が正しくても、読み取りを誤ることはありますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q08#ask-jt)

正しい箇所を引用していても、意味を取り違えることがあります。引用は、担当者が読み取りの正しさを原本で確かめる手掛かりです。JTは資料の版と引用箇所を照合します。担当者はPDFの該当ページや動画の該当場面で「誰が支払ったか」などを確かめ、案件情報を確定します。

**根拠** [ファイル形式別の根拠](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/97d738f4d50174223b37420cbe76fad2?lang=ja&answer=Q08)

<a id="q23"></a>

### [Q23 · 複数の担当者が一斉に資料を登録するとどうなりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q23#ask-jt)

Cloud Tasksが読解依頼を受け付け、担当者は同じブラウザーから受付記録を開いて結果を確認できます。v1.0.84で資料の読解を50件同時に依頼した検証では、全件が完了し、すべての出典照合が通りました。完了時間の95パーセンタイルは約68秒です。この数値は当該負荷での資料読解を測ったものです。

**根拠** [質問と回答 · Q23](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/071047e84b68e3856ee5f56c8d8aa256?lang=ja&answer=Q23)

<a id="g07"></a>

### [G07 · 文章・PDF・画像・動画で、引用された根拠のどこを確認できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G07#ask-jt)

文章は引用行や抜粋、文字を選択できるPDFは元のページと該当箇所、PNG・JPEGは元画像、MP4は指定された時間帯を開けます。担当者は元の内容を見て、質問の根拠になるかを確かめます。

**根拠** [形式別に確認できる根拠](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c9037c55e7bc93e48b6134bcd0b8bc4d?lang=ja&answer=G07)

<a id="e32"></a>

### [E32 · 手元ではPDFが開けるのにJTに取り込めません。何を確認すればよいですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E32#ask-jt)

Cloud版で受け付けるPDFは、パスワード不要でテキストを抽出できる1～10ページの資料です。スキャン原稿は該当ページをPNGかJPEGにします。長い手順書は例外の記載も含めて必要ページを選んでください。

**根拠** [evidence.py · 31–46](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7c20228ad9e6cc933f12e845ba83b1fd?lang=ja&answer=E32)

<a id="e33"></a>

### [E33 · 音声だけの聞き取り録音をMP4に改名すれば読めますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E33#ask-jt)

録画は拡張子に加えて実データも検査し、映像トラックがあり長さ60秒以内であることを確認します。音声だけの場合は、担当者が確認した書き起こしをUTF-8のテキストとして取り込めます。

**根拠** [evidence.py · 21–37](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9778da0372e9b0a6166a351729d07a01?lang=ja&answer=E33) · [evidence.py · 54–64](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bc9c1c7efcf07fdd3449732a83c48657?lang=ja&answer=E33)

<a id="e34"></a>

### [E34 · 読解の受付番号があれば、正式な結果が保存された証拠ですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E34#ask-jt)

受付番号は依頼を識別するものです。完了結果を開く際には、作成元のセッション、処理完了状態、実行記録の番号と原資料の版の一致を確認します。処理中の依頼や照合できない結果は完了扱いにしません。

**根拠** [review\_jobs.py · 209–224](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/8975759962cbf1ebccd5f7776252248f?lang=ja&answer=E34)

<a id="k123"></a>

### [K123 · パスワード付きPDFを登録できますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K123#ask-jt)

登録時に暗号化PDFを検出すると処理を止めます。読み取り権限のある資料について、パスワードを必要としないPDFを用意して再登録します。

**根拠** [PDFの受付条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/a1bf3b2e758fe8e07616f070467b1a20?lang=ja&answer=K123)

<a id="k124"></a>

### [K124 · 手順書のテキストが文字コードエラーになるのはなぜ？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K124#ask-jt)

TXTは1 MiB以下のUTF-8で保存します。UTF-8のBOMは扱えます。空白だけの文書、NULを含むデータ、UTF-8として読めないデータは登録できません。

**根拠** [資料形式と容量の検査](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bc10dd1f4c052f65bcf5f8006a1cbe37?lang=ja&answer=K124)

<a id="k125"></a>

### [K125 · 画像ファイルのピクセル・容量上限は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K125#ask-jt)

PNG・JPEGとも1ファイル2 MiB以下、縦×横は1,600万画素以下です。実際の画像形式と拡張子が一致し、正常に読み込めることも検査します。

**根拠** [資料形式と容量の検査](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bc10dd1f4c052f65bcf5f8006a1cbe37?lang=ja&answer=K125)

<a id="k126"></a>

### [K126 · 録画は何秒まで入力できますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K126#ask-jt)

MP4は10 MiB以下、再生時間が0秒より長く60秒以下で、映像トラックが必要です。コンテナ内のffprobeで形式と再生時間を確認します。

**根拠** [資料形式と容量の検査](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bc10dd1f4c052f65bcf5f8006a1cbe37?lang=ja&answer=K126)

<a id="k127"></a>

### [K127 · 残り1枠に別タブから同時に2ファイル送ると？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K127#ask-jt)

同じワークスペースに4件ある状態の試験では、同時に送った2件のうち1件が登録され、もう1件には上限エラーが返りました。3件から始め、容量にも余裕がある試験では両方登録されました。

**根拠** [同時登録の上限試験](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d76d3ca177bab7df41073c1ade586ff2?lang=ja&answer=K127)

<a id="k128"></a>

### [K128 · 回線切断で同じ資料を二重送信したら？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K128#ask-jt)

同じリクエストキーに同じ内容を再送すると元の受付結果を返します。同じキーのまま内容が変わると競合として拒否します。回帰試験では登録数が1件のままで、原本のバイト列も一致しました。

**根拠** [資料の再送試験](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/3a7cdb76d7d4fd3bece75c7b3c548f93?lang=ja&answer=K128)

<a id="k129"></a>

### [K129 · 壊れた画像を入れるとワークスペースを作り直す必要がありますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K129#ask-jt)

破損画像、空白テキスト、文字のないPDFなどの入力試験では、不正な資料は一覧に残らず、同じワークスペースに正常なファイルを続けて登録できました。

**根拠** [不正資料の受付試験](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/a1a458c705872da1762a69317beb6d8a?lang=ja&answer=K129)

<a id="k130"></a>

### [K130 · 引用した文が別の行にある場合でも通りますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K130#ask-jt)

条件についての対話では、指定した資料の版と位置に引用文が実在するかを確認します。正しい文章でも行が違う例や、存在しない引用を返した例では、入力を拒否し、対話履歴に保存しません。

**根拠** [引用箇所と版の検証試験](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/046970aed94d0b4e4c8d8fbc089a4d9f?lang=ja&answer=K130)

<a id="k131"></a>

### [K131 · 動画の根拠に架空のセリフが混ざらない仕組みは？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K131#ask-jt)

媒体の参照は画像なら画像本体、動画なら実際の尺に収まる開始・終了時刻です。この参照の引用文欄は空であることを検査します。映っている内容が判断を支えるかは原本で確認できます。

**根拠** [媒体別の出典検証](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ae164af56929d85df330f779f9f3abb4?lang=ja&answer=K131)

<a id="k132"></a>

### [K132 · 規程同士が矛盾するというAIの指摘はどう検証しますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K132#ask-jt)

条件の対話で矛盾を返すには、異なる根拠箇所が2つ必要です。未解決の矛盾にはそのまま適用できる補足案を付けられません。担当者が該当箇所を読んで条件を明確にします。

**根拠** [対話の回答と出典の検証](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b9aac9271ad925821fd09718375242a1?lang=ja&answer=K132)

<a id="k133"></a>

### [K133 · 担当者の発言としてAIが補足を作ってしまったら？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K133#ask-jt)

担当者による補足として扱うには、現在のメッセージを引用する必要があります。入力との照合に失敗した回答は、担当者の発言として登録できません。候補を資料に取り込む段階でも明示確認が必要です。

**根拠** [対話の回答と出典の検証](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b9aac9271ad925821fd09718375242a1?lang=ja&answer=K133) · [確認済み補足の登録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/1a956d6aad41338dbddf2cf3487e64de?lang=ja&answer=K133)

<a id="k134"></a>

### [K134 · 資料と無関係な質問にも出典をひねり出しますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K134#ask-jt)

条件の対話には「対象外」の状態があります。回帰試験では、業務と関係しない問いに対し、適用候補や引用を空にした対象外の応答を受け付けます。

**根拠** [対象外の質問への応答試験](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/876e5397d496d8e0b94949e10da76c89?lang=ja&answer=K134)

<a id="k135"></a>

### [K135 · 同じ担当者説明を二度反映すると資料が二重になりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K135#ask-jt)

明示確認した、資料に記載済みの条件または担当者が与えた補足だけを新しい資料として取り込めます。同じ対話を再度取り込むと既存の資料IDを返します。承認済みの版がある場合は資料が更新された状態となり、ルールの適用には版の確認・承認が必要です。

**根拠** [確認済み補足の登録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/1a956d6aad41338dbddf2cf3487e64de?lang=ja&answer=K135)

<a id="k136"></a>

### [K136 · 同じワークスペースを別タブで開き、古い条件対話から質問したら？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K136#ask-jt)

対話の直前のターン、資料・版の状態、出典のハッシュを照合します。編集中に資料や対話が変わった場合は競合または古い状態として止め、最新の対話を開き直すよう促します。

**根拠** [対話の版・資料・直前ターンの照合](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/523a484c46ae11f891747a6f6dc7c34b?lang=ja&answer=K136)

<a id="k137"></a>

### [K137 · キューの仕事はどのデプロイ版が処理しますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K137#ask-jt)

配送用の署名にはワーカーのURL、コードのハッシュ、依頼IDが含まれます。ワーカーは署名と保存済みの版を確認し、異なる版で依頼を処理しません。

**根拠** [ワーカー・依頼・リビジョンの結び付け](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c69a939d61771597fb3ffba84eedfd00?lang=ja&answer=K137) · [中断したモデル処理の扱い](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/027e394740d57f5f4c0ae0d1f73b22b2?lang=ja&answer=K137)

<a id="k138"></a>

### [K138 · 同じ資料で「業務を整理」を続けて押すと？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K138#ask-jt)

ワークスペースの版、目的、言語、資料IDと内容ハッシュを比較します。対象が同じで現在も有効な処理中の依頼は再利用し、完了済みでも記録が現在の結果と一致し、明示的な再試行でなければ再利用できます。

**根拠** [資料レビュー依頼の再利用](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f0b0d8a98d428f0f4015ad2401e7e5ca?lang=ja&answer=K138)

<a id="k139"></a>

### [K139 · AIが資料を読んでいる間に手順書を差し替えたら？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K139#ask-jt)

ワーカーは依頼ID、版、目的、資料IDの一覧、直前のレビュー記録などを確認します。保存時にも対象と資料のハッシュを照合し、古くなった依頼の結果で現在のレビューを更新しません。

**根拠** [資料レビュー確定時の状態照合](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/0af8d28245f08215f9b869d29c559ed9?lang=ja&answer=K139)

<a id="k140"></a>

### [K140 · Gemini呼び出し中にワーカーが停止した場合、すぐ二重課金になりませんか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K140#ask-jt)

生成中にワーカーが停止し、保存済みのモデル応答がないままリースが切れた場合、依頼は実行結果を確認できない状態になります。そのリース切れだけを理由に同じ生成をもう一度開始しません。資料は保存されています。

**根拠** [中断したモデル処理の扱い](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/027e394740d57f5f4c0ae0d1f73b22b2?lang=ja&answer=K140)

<a id="k141"></a>

### [K141 · モデル応答の保存後、結果の確定だけ失敗したら？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K141#ask-jt)

モデルの応答をすでに永続化できていれば、一時的な確定処理の失敗後にそのチェックポイントから保存を再試行できます。実装は再試行回数を制限し、この経路では新しいモデル呼び出しを予約しません。

**根拠** [応答保存後の再試行](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/1000c1db8f85fbfabff581e912588cf0?lang=ja&answer=K141)

<a id="k142"></a>

### [K142 · レビューが完了する前に結果だけ取得できますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K142#ask-jt)

結果を返す前に依頼の所有者と完了状態を確認します。保存結果のトレースIDと資料ハッシュが依頼の記録と一致しない場合、検証できない結果として返却を止めます。

**根拠** [レビュー結果照合](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/8975759962cbf1ebccd5f7776252248f?lang=ja&answer=K142)

<a id="k179"></a>

### [K179 · Excelブックをそのまま業務資料として登録できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K179#ask-jt)

資料登録では、Excelの.xlsx・.xlsファイルを受け付けません。必要なセルを行名・列名とともにUTF-8のTXTとして保存するか、該当するシートを文字選択可能なPDFに出力します。PDFは10ページ・5 MiB以内です。出力後に金額や見出しを確認して登録してください。

**根拠** [資料登録の対応形式とPDFの検査](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/765005d220bcd544914bc6434f0dd7de?lang=ja&answer=K179)

<a id="rules"></a>

## 判断条件を作って試す

<a id="q01"></a>

### [Q01 · Geminiは手順書に書かれていない判断条件をどう見つけますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q01#ask-jt)

実機では、領収書を規程と照合し、扱いが書かれていないケースを特定しました。規程3行目は会社宛の領収書だけを扱い、領収書2ページ目の宛名は、286ドルを支払ったローワンさん本人でした。Geminiはこの2か所を示して本人宛ならどう扱うかを尋ねました。規程に条件を一文加えると、その行を引用し、質問は0件になりました。

**根拠** [ローワンさんの2件の読解記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/65ed5fd1e3a0548cd5a489dabdb8f9bb?lang=ja&answer=Q01) · [元の出張旅費規程（3行目）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/45be488d7f28582f0b518518dfa4bcd4?lang=ja&answer=Q01) · [ローワンさんの領収書（2ページ目）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/44099bd2b6c18a75cc4626a1a0712ab3?lang=ja&answer=Q01#page=2)

<a id="q07"></a>

### [Q07 · 領収書の宛名に注目するよう、あらかじめ指示したのですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q07#ask-jt)

宛名には触れず、「上長に回す前に宿泊費申請の書類を確認してください」とだけ依頼しました。同じ申請書と依頼文を使い、各版を新規画面で1回ずつ実行しました。元の規程での質問は「会社宛ではなく従業員個人宛の領収書を、出張担当者はどう扱えばよいですか」です（日本語訳）。もう一方の規程には本人宛の条件を一文加えました。

会社宛の条件のみ：質問数：1件、Geminiが示した根拠：規程3行目と、ローワン・エリスさんの申請PDFの2ページ目

本人宛の条件を追記：質問数：0件、Geminiが示した根拠：規程3行目と、本人宛も受理できると追記した6行目

**根拠** [ローワンさんの2件の読解記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/65ed5fd1e3a0548cd5a489dabdb8f9bb?lang=ja&answer=Q07)

<a id="q12"></a>

### [Q12 · 必要な根拠が足りない場合や、承認済みの条件が矛盾する場合はどうなりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q12#ask-jt)

承認済みの条件を適用するために必要な案件情報が欠けていれば、保留して人の確認に戻します。同じ優先順位の条件が異なる処理を求める場合も保留します。一方、金額の不一致が確認でき、訂正に戻す条件が承認済みなら、その条件を適用します。理由は判定記録で確認できます。

**根拠** [承認された版を案件に適用する仕組み](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f9fe649b7fc00a4c7f4395b89e982cde?lang=ja&answer=Q12)

<a id="q29"></a>

### [Q29 · AIの確信度がどれくらいなら案件を先に進めますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q29#ask-jt)

先に進めるかは、確認済みの案件情報が承認された条件を満たすかで決まります。サムさんの名前がはっきり読めても、それだけで書類確認は完了しません。宿泊日程、宿泊者、支払状況、本人支払額も照合します。適用する版・案件情報・開始時の状態が同じなら、次の対応も同じです。

**根拠** [承認された版を案件に適用する仕組み](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f9fe649b7fc00a4c7f4395b89e982cde?lang=ja&answer=Q29)

<a id="e06"></a>

### [E06 · 練習中の処理が同じ段階を繰り返しました。直した後、同じ条件で再検証できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E06#ask-jt)

対象となる初回の練習が循環やステップ上限で停止した場合、修正内容を承認して再開します。JTは元の案件の順序と、各案件・開始時点の状態が変わっていないことを確認します。

**根拠** [baseline\_recovery.py · 22–33](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d10372189a459ceb9bcbc18c54d16019?lang=ja&answer=E06) · [baseline\_recovery.py · 48–60](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/23c8a46af743ef15a22aae489c116c3e?lang=ja&answer=E06)

<a id="e07"></a>

### [E07 · 最初の対応だけ合っていて、後続処理が完了しなかった案件も一致に数えますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E07#ask-jt)

新規案件の確認では、最初の対応と終了までの経過を別々に記録します。同じ判断状態を繰り返して停止した場合、初動が期待どおりでも結果は「未完了」です。

**根拠** [fresh\_check.py · 85–105](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b7d046213aa30325c58f34f34f96b8dd?lang=ja&answer=E07) · [fresh\_check.py · 119–129](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6bb6ff22acb785954e6a66c693a9c65f?lang=ja&answer=E07)

<a id="e08"></a>

### [E08 · 手順書と担当者メモの指示が正反対です。どちらかがそのまま条件になりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E08#ask-jt)

判断条件の相談では、矛盾を示す別々の2箇所と確認すべき点を記録します。どちらを採用するかが未解決の間は条件に加えません。根拠のある記載、または担当者が明示した説明を確認して補足します。

**根拠** [condition\_chat.py · 116–126](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/169afc7ca3f6ce175ac587879ebc8f13?lang=ja&answer=E08) · [condition\_chat.py · 146–157](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/17d4b4e112d72c259b31fc8c34c0ae9d?lang=ja&answer=E08)

<a id="e09"></a>

### [E09 · 条件を作る段階で見つかる矛盾と、案件に当てて初めて見つかる矛盾はどう違いますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E09#ask-jt)

同じ優先順位で条件式が同一なのに対応が異なる案は、条件の検証時に拒否します。別々の条件式が特定案件で同時に成立し、同じ優先順位で対応が割れた場合は、その案件を保留します。

**根拠** [models.py · 89–94](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/16e52d58aaa43a705c7800adb059fc1a?lang=ja&answer=E09) · [models.py · 170–178](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/485204ff085f72193daa382ce2ec5628?lang=ja&answer=E09)

<a id="e10"></a>

### [E10 · 優先度の高い例外が未確定でも、緩い一般条件で先へ進めますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E10#ask-jt)

優先順位に沿って評価し、その段階の条件を確定できなければ保留します。下位の許可条件を使ってそのまま進めることはできません。

**根拠** [models.py · 160–179](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/78dc1b3480f5dc47df5a7bb0e0f25661?lang=ja&answer=E10)

<a id="e11"></a>

### [E11 · 例外を登録するときに、新しい項目をそのまま判断式に書けますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E11#ask-jt)

新しい項目は先に定義し、承認してから条件に使います。項目同士を比較する場合は両方の定義と型をそろえ、大小比較には数値項目を使います。

**根拠** [models.py · 68–81](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/33dab40db3360ebc6b31e51ae4668fc3?lang=ja&answer=E11)

<a id="e12"></a>

### [E12 · 一つの業務に設定できる項目・条件・対応の上限は。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E12#ask-jt)

入力と状態を合わせて60項目、判断ルール100件、対応20種類までです。項目、ルール、対応はそれぞれ識別子の重複を認めず、既定の対応には人が確認する保留を指定します。

**根拠** [models.py · 40–54](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/819de26694616da568552f4dbced544e?lang=ja&answer=E12)

<a id="e13"></a>

### [E13 · 次の担当者が資料にないとき、AIが担当者名を補ってルールにできますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E13#ask-jt)

ルールに次の対応や担当者を指定する場合、その記載が引用した原文に含まれる必要があります。裏付けのない担当者指定は検証で拒否されます。担当者が必要な指示を補い、確認に回します。

**根拠** [models.py · 94–103](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f1b2467a022bda1b49776499effa414e?lang=ja&answer=E13)

<a id="e14"></a>

### [E14 · 不明な金額には0、確認できない項目には「いいえ」を入れてよいですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E14#ask-jt)

未確定の値は未入力として保持します。金額の0や真偽値の「いいえ」は、それぞれ確認できた値です。値の有無を調べる条件では、未入力と区別します。

**根拠** [models.py · 27–38](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/cd3cea25b443d04d4330a3d239433b49?lang=ja&answer=E14) · [models.py · 121–139](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b6a4b6bfeac883cba809035a1cadabd1?lang=ja&answer=E14)

<a id="e38"></a>

### [E38 · 比較記録にない条件で絞り込んで件数を聞いたら、どうなりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E38#ask-jt)

件数の照会には記録された分類と入力項目を使います。指定の条件を記録に結び付けられなければ、その条件の件数は回答できません。絞り込みを外して全件数を代わりに返すことはしません。

**根拠** [comparison\_answer.py · 35–46](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6ee11d1afd28feb40f3bae763bb8ecb9?lang=ja&answer=E38) · [comparison\_answer.py · 57–66](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4e41aee8662e507146bad3755bfc91dc?lang=ja&answer=E38)

<a id="e39"></a>

### [E39 · 新規案件で値が分からない項目は、項目ごと省略してよいですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E39#ask-jt)

新規案件の登録時には、定義済みの入力・開始状態の項目をすべて渡し、不明な値をnullにします。JTは項目名と型を検査してから確認に進みます。

**根拠** [fresh\_check.py · 146–163](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/032d0b87bc1f761c426dd4b0113aad64?lang=ja&answer=E39)

<a id="approvals"></a>

## 判断条件を承認して適用する

<a id="q14"></a>

### [Q14 · 条件案は誰が承認しますか。根拠資料が改訂されたらどうなりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q14#ask-jt)

承認者は、どの版の条件案を承認するのかを確認します。業務担当者が根拠を確認し、指定した承認者に専用リンクを渡せます。JTは承認者・日時・版を記録し、案件の処理を確定する前に資料を識別するハッシュ値と版を照合します。根拠が変われば改めて確認します。承認済みの旧版を指定して比較することもできます。

**根拠** [承認された版を案件に適用する仕組み](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f9fe649b7fc00a4c7f4395b89e982cde?lang=ja&answer=Q14)

<a id="q15"></a>

### [Q15 · 同じ依頼を再送したとき、記録の重複や食い違いをどう防ぎますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q15#ask-jt)

同じ識別キーで同じ資料の登録を再送した場合、最初の受付記録を返せます。承認済みの処理を確定する前には、案件の現在の状態も照合します。新しい状態と実行記録はFirestoreの一つのトランザクションで保存します。後から結果を開けば、適用した条件と根拠資料の版までたどれます。

**根拠** [承認された版を案件に適用する仕組み](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f9fe649b7fc00a4c7f4395b89e982cde?lang=ja&answer=Q15)

<a id="q27"></a>

### [Q27 · 担当者の回答を下書き保存しただけで、案件の扱いは変わりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q27#ask-jt)

下書きの段階では、それまでに承認された条件が有効です。v1.0.99の通常APIを使ったローカル検証で、請求書番号が重複した2件を再処理しました。説明を保存する前も、下書き保存後も、両方が保留でした。その後、検証用に条件を承認し、同じ2件をもう一度処理しました。

**根拠** [請求書2件で承認の前後を確認するテスト](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2a14888e8092dd1d7497a2a47cfcd1cf?lang=ja&answer=Q27)

<a id="e01"></a>

### [E01 · 翌日に承認リンクを開いたら期限切れでした。どうすればよいですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E01#ask-jt)

承認依頼の有効期間は発行から24時間です。業務担当者にリンクの再発行を依頼し、新しい依頼に紐づく案を確認してください。

**根拠** [responsible\_approval.py · 74–82](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b9aa86045734a5eb7c1b4f880699951c?lang=ja&answer=E01) · [responsible\_approval.py · 110–122](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/a1b119921e318b49d208a284f2bbd3b2?lang=ja&answer=E01)

<a id="e02"></a>

### [E02 · 承認ボタンを押した直後に通信が切れました。もう一度押すと二重承認になりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E02#ask-jt)

リンクの有効期間内なら、同じ依頼の確定を再度行えます。初回の承認が保存済みなら、その記録の版と承認時刻が返ります。

**根拠** [responsible\_approval.py · 150–171](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/50015be9616c7d0bb59978dfa2ed30ea?lang=ja&answer=E02)

<a id="e03"></a>

### [E03 · 開きっぱなしの承認画面で、差し替え前の案を承認できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E03#ask-jt)

JTは承認依頼、元の版、案の内容、根拠資料の版を現在の状態と照合します。差があれば、業務担当者が現在の案を確認し直す必要があります。

**根拠** [responsible\_approval.py · 125–147](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/38f45f12f7f7f4bdb9d0c19d1f8cd166?lang=ja&answer=E03)

<a id="e04"></a>

### [E04 · 別の承認者に送るリンクには、何が表示されますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E04#ask-jt)

業務の目的、承認予定の版、判断条件、実行可能な対応、資料名、確認者のメモ、指定された承認者名を表示します。確定する際は指定の氏名を入力し、条件を確認したことを明示します。

**根拠** [responsible\_approval.py · 137–154](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/88a8049f99a581452faad2dbbca1995a?lang=ja&answer=E04)

<a id="e05"></a>

### [E05 · 誤った補足案を作り直して失敗したら、元の案が承認されてしまいますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E05#ask-jt)

修正の対象に指定した補足案は承認対象から外れます。修正案を生成できなかった場合も元のリンクは無効のままで、以前の文章と条件は記録に残ります。

**根拠** [teaching\_revision.py · 9–27](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/0a61ed454cc9826e9a9abbb1fbb1b803?lang=ja&answer=E05)

<a id="e26"></a>

### [E26 · 説明した人、文章を書いた人、承認した人は同じ人として扱われますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E26#ask-jt)

それぞれ別の立場として扱います。原文、承認記録、該当箇所に記録された説明者を照合できます。説明者の記録は申告に基づきます。条件の承認者名は、個別案件の支払いを承認した人の記録とは別です。

**根拠** [comparison\_answer.py · 30–34](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f78363f33ce3b7fcccb8dd5fe5ed6d72?lang=ja&answer=E26) · [comparison\_answer.py · 47–55](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/758d1c6e4abbd81ed5477bc002d2da20?lang=ja&answer=E26)

<a id="e37"></a>

### [E37 · 条件の相談で補足を確認しました。その操作で何が保存されますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E37#ask-jt)

資料に記載された条件、または担当者が明示した説明を、確認後にテキスト資料として追加します。その相談が現在の資料・条件の版に対応しているか照合します。保存した説明をルールとして有効にするには、案の承認が必要です。

**根拠** [condition\_chat.py · 113–126](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c424441f88dd32b653f707784a52af99?lang=ja&answer=E37) · [condition\_chat.py · 146–164](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/a6baac33b729966779cd1425e9408419?lang=ja&answer=E37) · [condition\_chat.py · 165–176](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/3128832c38450290dec7d303d5d0585b?lang=ja&answer=E37)

<a id="k143"></a>

### [K143 · 同じ優先順位で別々の対応が両方成立したら？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K143#ask-jt)

同一順位で成立したルールが異なるアクションを返す場合、エンジンはどちらも選ばず規定の保留にします。人が矛盾を解消してから新しい条件を適用できます。

**根拠** [優先順位・条件不明・競合の評価](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/40ad83837239d37d51c4b41d40754821?lang=ja&answer=K143)

<a id="k144"></a>

### [K144 · 同じ優先順位で複数ルールが同じ対応を指す場合は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K144#ask-jt)

その順位で不明の条件がなく、成立したルールがすべて同じ対応を指せば、そのアクションを返します。成立した各ルールのIDが結果に残り、どの条件が一致したか確認できます。

**根拠** [優先順位・条件不明・競合の評価](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/40ad83837239d37d51c4b41d40754821?lang=ja&answer=K144)

<a id="k145"></a>

### [K145 · どの承認済みルールにも一致しない案件をどう説明しますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K145#ask-jt)

該当するルールのIDは空にし、承認済み条件で完了を許可できない理由と既定の保留を記録します。規定の引き継ぎ先に出典が設定されていれば、その出典を添えます。

**根拠** [承認条件と実行判断](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9f994ebbf237b7e4ae81826380dcc865?lang=ja&answer=K145) · [優先順位・条件不明・競合の評価](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/40ad83837239d37d51c4b41d40754821?lang=ja&answer=K145)

<a id="k146"></a>

### [K146 · 金額項目同士の比較で片方のデータ型が不正だったら？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K146#ask-jt)

項目同士を比較する条件では左右の項目を宣言済みの型と照合します。項目定義がない、または値が型の検査に通らない場合は既定の対応に戻し、人の確認が必要な理由を返します。

**根拠** [優先順位・条件不明・競合の評価](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/40ad83837239d37d51c4b41d40754821?lang=ja&answer=K146)

<a id="k147"></a>

### [K147 · 人の承認者や出典が抜けたルールをコードで動かせますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K147#ask-jt)

承認済みルールの実行経路では、定義全体を検証した上で、ルールが少なくとも1件あり、各ルールに人による承認記録と出典があることを確認します。条件を満たさない定義は実行前に拒否します。

**根拠** [承認条件と実行判断](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9f994ebbf237b7e4ae81826380dcc865?lang=ja&answer=K147)

<a id="k148"></a>

### [K148 · ケース更新だけ成功して証跡が残らないことは？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K148#ask-jt)

確定した案件の状態と実行レシートはFirestoreの同一トランザクションで書き込みます。実行レシートは行った対応の記録です。モデル処理などの詳細を追うトレースは別に保存します。

**根拠** [案件状態と実行レシート](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/049cea2cc5404c9bb3b324530dfb0932?lang=ja&answer=K148)

<a id="k149"></a>

### [K149 · 案件の同じ実行ステップを再送すると？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K149#ask-jt)

同じ操作の実行レシートがすでにある場合はそのレシートを重複リクエストとして返します。案件・試行・ステップに紐づくレシートIDを使い、完了済み操作を再実行する必要がないようにしています。

**根拠** [実行済みステップの再送](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/3910c3667ec71e82e848cf0f203b0816?lang=ja&answer=K149) · [実行レシートと案件の同時確定](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/afd996b90d4c5a2c8059cd1b985f71aa?lang=ja&answer=K149)

<a id="k150"></a>

### [K150 · 承認リンクはSSOで本人を証明する仕組みですか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K150#ask-jt)

リンクは対象の提案と照合し、確定時には指定した承認者名との一致と明示的な確認が必要です。これはこの試作版の承認記録です。企業の認証基盤と結び付いた本人確認については、導入先のアクセス管理として別途定めます。

**根拠** [責任者の確認と承認](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/3e06e16c988b5f704b713186dcaa8898?lang=ja&answer=K150)

<a id="k151"></a>

### [K151 · 異なる人が同じ元版の案を同時に承認したら？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K151#ask-jt)

確定トランザクション内でワークスペースの現在の版と案の元版を比較します。先に別の承認で版が進んでいれば競合として拒否し、現在の版を開き直すよう促します。

**根拠** [承認時の元版・資料の検査](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/34498daca4d23aea56dbc4ec9eafcfca?lang=ja&answer=K151)

<a id="k152"></a>

### [K152 · 以前の承認条件に戻すと履歴は書き換わりますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K152#ask-jt)

選択した承認済み版を複製し、現在の版の次の番号で記録します。再利用元と責任者を残し、出典と現在の版を照合します。資料が更新済みなら先に確認が必要です。

**根拠** [過去版を再利用する処理](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f6709220e64401ffdee3279f268c262b?lang=ja&answer=K152)

<a id="handover"></a>

## 判断を引き継ぐ・過去の案件を比較する

<a id="q19"></a>

### [Q19 · 後任に判断のポイントが伝わったか、どう確かめられますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q19#ask-jt)

後任は、新しい案件について、JTの判定を見る前に次の対応を選び、その理由を書きます。手元には案件の事実、承認済みの手順、根拠の引用箇所があります。JTが後任の選んだ対応と承認済み条件による判定を照合します。引き継ぎ元は、結論が一致したかに加え、理由を原資料と見比べ、同じ条件に着目したかを確認できます。

**根拠** [質問と回答 · Q19](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bcb5bff677d7ec7142f35368a53a8bd4?lang=ja&answer=Q19)

<a id="q25"></a>

### [Q25 · 似た2件を、ある担当者が「進める」「保留」に分けた理由を聞けますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q25#ask-jt)

JTが当初同じ判断をした2件を選び、同じ担当者が実際には対応を分けたことを記録します。Geminiが案件情報から確認すべき違いを選び、JTがその点について質問を表示します。たとえば同じ請求書番号でも、前回と別の納品を確認できたかが違えば、その違いが判断に影響したかを担当者に聞けます。

**根拠** [請求書2件で承認の前後を確認するテスト](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2a14888e8092dd1d7497a2a47cfcd1cf?lang=ja&answer=Q25)

<a id="q26"></a>

### [Q26 · 記録されている項目がすべて同じなら、何を質問しますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q26#ask-jt)

「ほかにどの資料や情報を見て判断しましたか」と尋ねます。担当者が納品書や連絡事項を別途確認していた可能性があります。まず、実際に何を見て対応を分けたかを確かめ、その根拠を条件案に使えます。

**根拠** [記録された事実が同じ場合のテスト](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/342abb80ec460835c203c5c4c1b06abd?lang=ja&answer=Q26)

<a id="e15"></a>

### [E15 · 引継ぎファイルを渡すと、元の業務画面を開けない相手にも何が見えますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E15#ask-jt)

選んだ案件の入力値と開始状態、承認済み条件、引用文、資料名と参照箇所が入ります。受け手に渡す前に、その案件と引用内容を共有してよいか確認してください。

**根拠** [handoff\_packet.py · 38–48](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/1dca6e3ccc31b49411cab3bdf505b61b?lang=ja&answer=E15) · [handoff\_packet.py · 59–76](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d5c500cbf729870360c1a8a611a97bd8?lang=ja&answer=E15)

<a id="e16"></a>

### [E16 · 引継ぎ回答を取り込めたら、回答者本人の認証も済んでいますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E16#ask-jt)

JTは元の依頼と回答の対応、ファイルの整合性を確認します。引継ぎ記録では回答者の本人確認は未実施として扱います。本人確認が必要な運用では別途確認してください。

**根拠** [handoff\_packet.py · 127–155](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9e9e149b7ad7f549c185f8fcf041647e?lang=ja&answer=E16)

<a id="e17"></a>

### [E17 · 案件名を変えたのに、同じ内容で新しい引継ぎ問題を作れないのはなぜですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E17#ask-jt)

重複の判定には案件名ではなく入力値を使います。確認済みの案件や既存案件と同じ入力は再出題できません。同じ版で予約済みの依頼と完全に同じなら既存ファイルを返し、同じ入力に別の依頼が重なると受付を止めます。

**根拠** [handoff\_packet.py · 97–114](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2e911fb8883aae9356b31b9e3d3e0689?lang=ja&answer=E17)

<a id="e18"></a>

### [E18 · 引継ぎ問題だけ先に大量発行し、後でまとめて回答を回収できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E18#ask-jt)

一つのワークスペースで発行できる依頼は20件までです。未回答の依頼も新規案件の確認枠を予約します。保存済みと予約済みの合計で20枠を使うと、追加発行を停止します。

**根拠** [handoff\_packet.py · 103–116](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6b5cf8449585c6b3a5a9e0303dcce1a3?lang=ja&answer=E18)

<a id="e40"></a>

### [E40 · 履歴は、削除不能の監査保管庫として使えますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E40#ask-jt)

確定済みの記録は上書きできません。一方で、作業中の内容とテスト結果を残し、所有者が明示的に確認して指定の履歴だけを削除する機能があります。永久保存が必要な業務には別途保管の仕組みが必要です。

**根拠** [history.py · 15–39](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ac7459a6b08cf92a9ea0d5ea7867f21f?lang=ja&answer=E40) · [history.py · 92–115](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ceace41f8dbfe7a1da365598891f21a6?lang=ja&answer=E40)

<a id="e41"></a>

### [E41 · 同じ担当者の2案件を比べる画面で、質問文はすべてGeminiが書くのですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E41#ask-jt)

2案件の比較では、Geminiが質問の着眼点と最大3つの関連項目を選び、JTがその選択を検証して英語または日本語の質問文を組み立てます。別途記録したRowanさんの資料読解では、Geminiが実際に返した質問文を確認できます。

**根拠** [contrast\_question.py · 207–239](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e862027cdd4de102e58b5235b0ba260b?lang=ja&answer=E41) · [rowan-review.json · 17–35](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/3a080711d6a6ea2c9c5d498e1f16060e?lang=ja&answer=E41)

<a id="e42"></a>

### [E42 · 質問を作っている途中で、元案件の事実が訂正されたらどうなりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E42#ask-jt)

2件比較の検証では、質問生成中に案件の事実を変更すると、元の状態で作った質問は保存されませんでした。実行結果の記録を変更した別の検証では、古い比較を使った質問・補足案・承認も停止しました。

**根拠** [test\_contrast\_question.py · 124–146](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d3d190177a76da99841375883b32fe10?lang=ja&answer=E42)

<a id="e44"></a>

### [E44 · 別々の2人の判断が分かれました。「同じ担当者の判断差」として登録できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E44#ask-jt)

この比較は同じ担当者が一方を進め、もう一方を保留したことを確認できる場合に使います。JTが記録した開始状態と最初の対応も一致する必要があります。別々の人の意見の違いは、その事情を区別して確認します。

**根拠** [contrast\_question.py · 45–55](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e4ff3e5d67e238ca7f2f631ef64cac75?lang=ja&answer=E44) · [contrast\_question.py · 198–203](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/da6d9587208ba949e1e9de61135ed3bb?lang=ja&answer=E44)

<a id="k153"></a>

### [K153 · 最終確定した履歴にどんな情報が残りますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K153#ask-jt)

記録種別、責任者名、時刻、任意メモ、確定時のスナップショット、資料情報とハッシュを残します。記録には自身のハッシュと直前の記録IDがあり、どの順で確定したかを追えます。

**根拠** [確定履歴の構造](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4fd9c8efec5b50d98a61eade5beb62fa?lang=ja&answer=K153)

<a id="k154"></a>

### [K154 · 確定履歴を消したら現在の試行まで消えますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K154#ask-jt)

履歴削除は、所有しているワークスペースの指定した確定スナップショットを明示確認の上で削除します。運用中の案件や試行結果は保持されます。一括リセットの際に対象一覧が変わっていれば中止します。

**根拠** [履歴削除の対象範囲](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c3ca233e5b13e593ee7c9caca710dfb3?lang=ja&answer=K154)

<a id="k155"></a>

### [K155 · 進行中の試行結果を最終記録として残せますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K155#ask-jt)

試行の処理が完了または停止するまで結果確定を待ち、当時の資料情報と実行時のハッシュを照合します。試行・案件処理・指標・実行レシートを固定し、詳細な抽出トレースは元の試行との関連を維持します。

**根拠** [試行結果の確定](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/44d29dd96fc4794e67ea39edd46595b3?lang=ja&answer=K155)

<a id="k156"></a>

### [K156 · 承認前後で別のデータセットを使っても比較成立になりますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K156#ask-jt)

比較ではワークスペース、モード、データ区分・ハッシュ、繰り返し回数、案件ID、モデル設定などの一致を確認します。実行方式、版の順序、実行完了、資料版の互換性も確認し、すべてを満たすと比較可能とします。

**根拠** [前後比較の成立条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e1efb592d54358eeeddbc348086d93a2?lang=ja&answer=K156)

<a id="k157"></a>

### [K157 · 停止した試行でも承認前後の成功比較として使えますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K157#ask-jt)

承認済みルールを使う練習案件同士の比較では、両方の試行で全対象案件が完了し、各案件のレシートが存在する必要があります。停止した記録は閲覧できますが、未確定の案件を含めて比較成立とはしません。

**根拠** [前後比較の成立条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e1efb592d54358eeeddbc348086d93a2?lang=ja&answer=K157)

<a id="k158"></a>

### [K158 · 異なるアプリ版の結果を無条件で前後比較できますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K158#ask-jt)

通常は実行コードのハッシュ一致が条件です。過去の限定された組み合わせには、判断経路に影響しない変更として監査済みの例外があり、その場合は説明と両方の元ハッシュを残します。

**根拠** [前後比較の成立条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e1efb592d54358eeeddbc348086d93a2?lang=ja&answer=K158)

<a id="k159"></a>

### [K159 · 担当者の判断の違いを学ぶため、どんな2案件を選べますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K159#ask-jt)

同じ試行で完了した別々の練習案件から、初期状態とJTが記録した最初の対応が等しい2件を選びます。同じ担当者が一方を進め、一方を保留したという観察を確認して登録します。

**根拠** [判断の異なる2件の選択](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d567950662e49fab0861105703d74daa?lang=ja&answer=K159) · [比較する案件・状態・初回判断の検査](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6445ca69972263670b76d2fe17ae7a96?lang=ja&answer=K159)

<a id="expense-rules"></a>

## 領収書と申請内容を照合する

<a id="q06"></a>

### [Q06 · サムさんの領収書は正しく読めましたか。1ドルの変更にも気づきますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q06#ask-jt)

申請額は348ドルです。PDFの2ページ目には、宛名と宿泊者がサムさんで、本人が348ドルを支払ったことが記載されています。サムさんの実演用規程では、10行目に「本人宛なら担当者に確認する」と明記されています。別の読解検証で、申請額を348ドルのまま、領収書の本人支払額だけを349ドルに変えると、Geminiは1ドルの差を指摘し、訂正の根拠として規程8行目を示しました。

**根拠** [サムさんの領収書と1ドル差の検証](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ed94484b42841be3bfabdb227870caff?lang=ja&answer=Q06) · [サムさんの元の領収書（2ページ目）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=Q06#page=2) · [金額変更後の読解結果](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c223482e49b5050f2e04ddc6d0995d04?lang=ja&answer=Q06)

<a id="q09"></a>

### [Q09 · 担当者は、どのような条件を補いましたか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q09#ask-jt)

領収書の宛名と宿泊者がどちらも申請者本人であれば、本人宛でも受け付けられると説明しました。そのうえで、宿泊日程が承認済みの日程と一致し、領収書に本人の支払額と支払済みであることが明記され、申請額と一致する必要があります。日程変更の可否は上長が判断します。

**根拠** [案件別の結果と検証条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4aa02748c85e8f9d57b42d5a2ad979e3?lang=ja&answer=Q09)

<a id="q30"></a>

### [Q30 · 申請額が本人支払額と一致しても、保留すべき例はありますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q30#ask-jt)

本人支払184.75ドルと会社前払75.25ドルの合計は260ドルです。最終領収書の総額が220ドルなら、申請額と本人支払額が一致していても40ドルの差が残ります。この入力では公開版の経費ルールは書類確認を完了しました。ローカルの改善候補では、原資料で支払者が2者だけで調整額もないと確認できた場合に保留できました。

**根拠** [質問と回答 · Q30](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/0696c9636b888a8e4aad94754fff0222?lang=ja&answer=Q30)

<a id="e19"></a>

### [E19 · ホテルの総額と会社前払額が分かるなら、差額を本人支払額にしてよいですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E19#ask-jt)

公開した経費手順では、誰がいくら支払い、支払済みかを明記した資料を求めます。差額が計算できても、本人が実際に支払ったことは確認できないためです。

**根拠** [source\_sop.txt · 7–14](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/468ff166270f7073b6dcf10b5e37e965?lang=ja&answer=E19)

<a id="e20"></a>

### [E20 · 金額は一致していますが、宿泊者が別人です。上長確認と申請者への訂正依頼のどちらですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E20#ask-jt)

宿泊者名が申請者と異なると判明していれば訂正に戻します。宿泊日程の変更なら上長判断です。請求額と支払額が合っていても、この違いは残ります。

**根拠** [source\_sop.txt · 5–12](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/de077edecc190eba156474f5e0a48017?lang=ja&answer=E20)

<a id="e21"></a>

### [E21 · 円の申請額と米ドルの領収書を当日のレートで比較できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E21#ask-jt)

公開中の宿泊費の例はすべて米ドルで、為替換算を行いません。複数通貨の業務なら、比較に先立ち、どのレートと日付を用いるか、端数をどう扱うかを業務側で決める必要があります。

**根拠** [source\_sop.txt · 7–14](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/468ff166270f7073b6dcf10b5e37e965?lang=ja&answer=E21)

<a id="e22"></a>

### [E22 · 1ドル差は、承認前後で比較した4件の中で見つかったのですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E22#ask-jt)

1ドル差は別の読解テストです。Samさんの元の申請と本人支払は348ドルでした。領収書の支払額だけ349ドルに変え、348ドルの申請と照合しました。4件の比較で確かめたのは、本人宛領収書の条件を承認した効果です。

**根拠** [変更した領収書の読解結果](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/0d8bcec48f15dccbcbe8315afe7251d8?lang=ja&answer=E22) · [申請別の検証結果](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9d85912219e832717949ab719955f62f?lang=ja&answer=E22)

<a id="e23"></a>

### [E23 · Jordanさんの結果が「再実行」とされている理由は何ですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E23#ask-jt)

Jordanさんの添付を予約確認書だけの資料に差し替え、条件の補足前と承認後の両方で再評価したためです。どちらもホテルの最終領収書待ちでした。表示される10判断のうち、残る8判断は当初の実行記録です。

**根拠** [保存済みの判定と再実行した案件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d0292e8c02130ed35bbb227ca20bc229?lang=ja&answer=E23)

<a id="e25"></a>

### [E25 · 補足後の書類確認完了は1件ですか、2件ですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E25#ask-jt)

「補足後の合計」と「新たに完了した件数」を分けます。4件の例ではAlexさんが元から完了し、Samさんが新たに完了しました。補足後の合計は2件、増加は1件です。

**根拠** [comparison\_answer.py · 37–50](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c34929dabd97c25fd1f9168a85044621?lang=ja&answer=E25) · [comparison\_answer.py · 56–63](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f9ee2b858212b543bc0a6a4fa13f329b?lang=ja&answer=E25) · [条件変更の前後で比較した4件の結果](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/65dae370ed98a21051bfce82b3660984?lang=ja&answer=E25)

<a id="expense-four"></a>

## 経費申請4件の判断を比較する

<a id="q10"></a>

### [Q10 · 同じ案件に補足後の条件を適用すると、何が変わりましたか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q10#ask-jt)

新たに進んだのはサムさんだけです。書類確認を終え、上長の承認に回せる申請は4件中1件から2件になりました。

アレックス・モーガン：条件を補う前：書類確認が完了、条件を補った後：引き続き上長の承認へ

サム・リベラ：条件を補う前：本人宛を受理できるか保留、条件を補った後：書類確認が完了し、上長の承認へ

ジョーダン・チェン：条件を補う前：予約確認書のみで、領収書待ち、条件を補った後：引き続き領収書の提出待ち

テイラー・ブルックス：条件を補う前：宿泊日程の変更について判断待ち、条件を補った後：引き続き上長の日程変更判断待ち

**根拠** [案件別の結果と検証条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4aa02748c85e8f9d57b42d5a2ad979e3?lang=ja&answer=Q10)

<a id="q31"></a>

### [Q31 · サムさんの判定と根拠を確認し、自分でも資料の読解を試すには？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q31#ask-jt)

公開画面の「経費4件の判断を比較する」でサムさんを選ぶと、元の領収書と担当者の説明を確認できます。新たに読解を試すには、新しい作業画面で規程と申請・領収書のPDFを登録し、「業務を整理する」を実行します。公開のサンプル資料を使い、出た質問と、根拠として示された原文を照合できます。

**根拠** [各実演の確認方法](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bc797e6cdfa0c010ed73df2c1150d5ab?lang=ja&answer=Q31)

<a id="k001"></a>

### [K001 · Alexの申請額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K001#ask-jt)

Alex Morganの申請額は\$268.00です。申請書1ページ目で確認できます。

**根拠** [USD-261001 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K001#page=1)

<a id="k002"></a>

### [K002 · Alexの出張で承認された宿泊日程は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K002#ask-jt)

申請書上の承認済み宿泊期間は2026-09-03から2026-09-05までです。

**根拠** [USD-261001 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K002#page=1)

<a id="k003"></a>

### [K003 · Alexはいくら自分で支払いましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K003#ask-jt)

領収書の本人カード支払額は\$268.00で、支払済み（PAID）です。

**根拠** [USD-261001 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K003#page=2)

<a id="k004"></a>

### [K004 · Alexの宿泊費を会社はいくら前払いしましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K004#ask-jt)

Alex Morganの領収書に記載された会社前払額は\$0.00です。

**根拠** [USD-261001 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K004#page=2)

<a id="k005"></a>

### [K005 · Alexの領収書上の宿泊総額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K005#ask-jt)

ホテルが記載した宿泊総額は\$268.00です。本人負担額は本人カード支払欄で別に確認できます。

**根拠** [USD-261001 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K005#page=2)

<a id="k006"></a>

### [K006 · Alexの領収書は誰宛てですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K006#ask-jt)

領収書の宛名はCedarline Servicesです。宿泊者欄はAlex Morganです。

**根拠** [USD-261001 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K006#page=2)

<a id="k007"></a>

### [K007 · Alexが実際に宿泊した期間は承認日程と一致しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K007#ask-jt)

領収書上の宿泊は2026-09-03から2026-09-05です。申請書の承認日程と一致します。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K007#page=2)

<a id="k008"></a>

### [K008 · Alexの案件はどう判断されましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K008#ask-jt)

会社宛ての領収書で宿泊者、承認日程、本人支払額が一致します。初版・補足後とも書類確認完了で、支出承認は上長に残ります。

**根拠** [承認前後の再検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/521cfc888ef1ce7b2128e2887f9401f7?lang=ja&answer=K008) · [USD-261001 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K008#page=2)

<a id="k009"></a>

### [K009 · Alexの原資料はどのファイルですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K009#ask-jt)

公開比較の対象ファイルはUSD-261001.pdfです。1ページ目に申請内容、2ページ目にホテルの支払記録があります。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/422ea1b4871357b43116af7e880476af?lang=ja&answer=K009#page=2)

<a id="k010"></a>

### [K010 · Samの申請額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K010#ask-jt)

Sam Riveraの申請額は\$348.00です。申請書1ページ目で確認できます。

**根拠** [USD-261002 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K010#page=1)

<a id="k011"></a>

### [K011 · Samの出張で承認された宿泊日程は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K011#ask-jt)

申請書上の承認済み宿泊期間は2026-09-08から2026-09-10までです。

**根拠** [USD-261002 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K011#page=1)

<a id="k012"></a>

### [K012 · Samはいくら自分で支払いましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K012#ask-jt)

領収書の本人カード支払額は\$348.00で、支払済み（PAID）です。

**根拠** [USD-261002 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K012#page=2)

<a id="k013"></a>

### [K013 · Samの宿泊費を会社はいくら前払いしましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K013#ask-jt)

Sam Riveraの領収書に記載された会社前払額は\$0.00です。

**根拠** [USD-261002 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K013#page=2)

<a id="k014"></a>

### [K014 · Samの領収書上の宿泊総額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K014#ask-jt)

ホテルが記載した宿泊総額は\$348.00です。本人負担額は本人カード支払欄で別に確認できます。

**根拠** [USD-261002 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K014#page=2)

<a id="k015"></a>

### [K015 · Samの領収書は誰宛てですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K015#ask-jt)

領収書の宛名はSam Riveraです。宿泊者欄はSam Riveraです。

**根拠** [USD-261002 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K015#page=2)

<a id="k016"></a>

### [K016 · Samが実際に宿泊した期間は承認日程と一致しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K016#ask-jt)

領収書上の宿泊は2026-09-08から2026-09-10です。申請書の承認日程と一致します。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K016#page=2)

<a id="k017"></a>

### [K017 · Samの案件はどう判断されましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K017#ask-jt)

初版は本人宛て領収書の扱いが未定のため保留です。担当者の補足後は宛名・宿泊者・日程・本人支払済み348ドルがすべて一致し、書類確認が完了します。支出承認は上長が行います。

**根拠** [承認前後の再検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/521cfc888ef1ce7b2128e2887f9401f7?lang=ja&answer=K017) · [USD-261002 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K017#page=2)

<a id="k018"></a>

### [K018 · Samの原資料はどのファイルですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K018#ask-jt)

公開比較の対象ファイルはUSD-261002.pdfです。1ページ目に申請内容、2ページ目にホテルの支払記録があります。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/ec944aaf9c78d17a24436450308007fd?lang=ja&answer=K018#page=2)

<a id="k019"></a>

### [K019 · Jordanの申請額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K019#ask-jt)

Jordan Chenの申請額は\$312.00です。申請書1ページ目で確認できます。

**根拠** [USD-261003 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K019#page=1)

<a id="k020"></a>

### [K020 · Jordanの出張で承認された宿泊日程は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K020#ask-jt)

申請書上の承認済み宿泊期間は2026-09-12から2026-09-14までです。

**根拠** [USD-261003 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K020#page=1)

<a id="k021"></a>

### [K021 · Jordanはいくら自分で支払いましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K021#ask-jt)

公開比較の予約確認書には本人支払額が記載されていません。予約価格312ドルは支払済み額として使えません。

**根拠** [USD-261003 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K021#page=2)

<a id="k022"></a>

### [K022 · Jordanの宿泊費を会社はいくら前払いしましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K022#ask-jt)

予約確認書からは会社前払額を確認できません。0ドルという証拠もありません。

**根拠** [USD-261003 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K022#page=2)

<a id="k023"></a>

### [K023 · Jordanの領収書上の宿泊総額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K023#ask-jt)

公開比較の資料は予約価格312ドルを示しています。最終領収書がないため、最終的に精算された総額は未確認です。

**根拠** [USD-261003 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K023#page=2)

<a id="k024"></a>

### [K024 · Jordanの領収書は誰宛てですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K024#ask-jt)

公開比較の資料は予約確認書です。Jordanの名前は予約客として記載されていますが、最終領収書の宛名は確認できません。

**根拠** [USD-261003 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K024#page=2)

<a id="k025"></a>

### [K025 · Jordanが実際に宿泊した期間は承認日程と一致しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K025#ask-jt)

予約は2026-09-12から09-14で承認日程と一致します。実際に宿泊した日程は、公開比較の予約確認書だけでは確認できません。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K025#page=2)

<a id="k026"></a>

### [K026 · Jordanの案件はどう判断されましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K026#ask-jt)

公開比較で用いる差し替え資料は予約確認書です。312ドルの予約を示しますが、宿泊後の支払領収書がなく、補足の前後とも領収書待ちです。

**根拠** [承認前後の再検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/521cfc888ef1ce7b2128e2887f9401f7?lang=ja&answer=K026) · [USD-261003 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K026#page=2)

<a id="k027"></a>

### [K027 · Jordanの原資料はどのファイルですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K027#ask-jt)

公開比較の対象ファイルはUSD-261003-R2.pdfです。1ページ目に申請内容、2ページ目に差し替えた予約確認書があります。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/c00898ce0c6fdc79c83f91b1c02f3e28?lang=ja&answer=K027#page=2)

<a id="k028"></a>

### [K028 · Taylorの申請額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K028#ask-jt)

Taylor Brooksの申請額は\$396.00です。申請書1ページ目で確認できます。

**根拠** [USD-261004 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K028#page=1)

<a id="k029"></a>

### [K029 · Taylorの出張で承認された宿泊日程は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K029#ask-jt)

申請書上の承認済み宿泊期間は2026-09-18から2026-09-19までです。

**根拠** [USD-261004 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K029#page=1)

<a id="k030"></a>

### [K030 · Taylorはいくら自分で支払いましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K030#ask-jt)

領収書の本人カード支払額は\$396.00で、支払済み（PAID）です。

**根拠** [USD-261004 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K030#page=2)

<a id="k031"></a>

### [K031 · Taylorの宿泊費を会社はいくら前払いしましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K031#ask-jt)

Taylor Brooksの領収書に記載された会社前払額は\$0.00です。

**根拠** [USD-261004 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K031#page=2)

<a id="k032"></a>

### [K032 · Taylorの領収書上の宿泊総額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K032#ask-jt)

ホテルが記載した宿泊総額は\$396.00です。本人負担額は本人カード支払欄で別に確認できます。

**根拠** [USD-261004 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K032#page=2)

<a id="k033"></a>

### [K033 · Taylorの領収書は誰宛てですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K033#ask-jt)

領収書の宛名はCedarline Servicesです。宿泊者欄はTaylor Brooksです。

**根拠** [USD-261004 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K033#page=2)

<a id="k034"></a>

### [K034 · Taylorが実際に宿泊した期間は承認日程と一致しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K034#ask-jt)

領収書上の宿泊は2026-09-18から2026-09-20です。承認終了日より1日長く、延泊の判断は上長に残ります。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K034#page=2)

<a id="k035"></a>

### [K035 · Taylorの案件はどう判断されましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K035#ask-jt)

会社宛て領収書と本人支払396ドルは確認できますが、承認は9月19日までで、実際の退館は9月20日です。追加1泊の承認が必要なため、両版で上長の判断待ちです。

**根拠** [承認前後の再検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/521cfc888ef1ce7b2128e2887f9401f7?lang=ja&answer=K035) · [USD-261004 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K035#page=2)

<a id="k036"></a>

### [K036 · Taylorの原資料はどのファイルですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K036#ask-jt)

公開比較の対象ファイルはUSD-261004.pdfです。1ページ目に申請内容、2ページ目にホテルの支払記録があります。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b911ce9208f0070af87714f09a50d7ed?lang=ja&answer=K036#page=2)

<a id="expense-holdout"></a>

## 追加の経費申請2件で条件を試す

<a id="q11"></a>

### [Q11 · 条件を作る際に使わなかった案件にも適用できましたか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q11#ask-jt)

ケイシーさんの276ドルは書類確認が完了し、ジェイミーさんの424ドルは金額の訂正に戻りました。ジェイミーさんの本人支払額は264ドルで、会社の前払いが160ドルありました。宿泊代の総額は申請額と一致しても、本人が支払った額とは一致しません。

**根拠** [案件別の結果と検証条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4aa02748c85e8f9d57b42d5a2ad979e3?lang=ja&answer=Q11)

<a id="k037"></a>

### [K037 · Caseyの申請額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K037#ask-jt)

Casey Leeの申請額は\$276.00です。申請書1ページ目で確認できます。

**根拠** [USD-261005 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K037#page=1)

<a id="k038"></a>

### [K038 · Caseyの出張で承認された宿泊日程は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K038#ask-jt)

申請書上の承認済み宿泊期間は2026-09-23から2026-09-25までです。

**根拠** [USD-261005 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K038#page=1)

<a id="k039"></a>

### [K039 · Caseyはいくら自分で支払いましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K039#ask-jt)

領収書の本人カード支払額は\$276.00で、支払済み（PAID）です。

**根拠** [USD-261005 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K039#page=2)

<a id="k040"></a>

### [K040 · Caseyの宿泊費を会社はいくら前払いしましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K040#ask-jt)

Casey Leeの領収書に記載された会社前払額は\$0.00です。

**根拠** [USD-261005 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K040#page=2)

<a id="k041"></a>

### [K041 · Caseyの領収書上の宿泊総額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K041#ask-jt)

ホテルが記載した宿泊総額は\$276.00です。本人負担額は本人カード支払欄で別に確認できます。

**根拠** [USD-261005 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K041#page=2)

<a id="k042"></a>

### [K042 · Caseyの領収書は誰宛てですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K042#ask-jt)

領収書の宛名はCasey Leeです。宿泊者欄はCasey Leeです。

**根拠** [USD-261005 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K042#page=2)

<a id="k043"></a>

### [K043 · Caseyが実際に宿泊した期間は承認日程と一致しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K043#ask-jt)

領収書上の宿泊は2026-09-23から2026-09-25です。申請書の承認日程と一致します。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K043#page=2)

<a id="k044"></a>

### [K044 · Caseyの案件はどう判断されましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K044#ask-jt)

追加事例として承認済みの条件を初めて適用しました。本人宛て領収書に本人の276ドルの支払い、宿泊者、承認日程の一致があり、書類確認完了です。

**根拠** [承認前後の再検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/521cfc888ef1ce7b2128e2887f9401f7?lang=ja&answer=K044) · [USD-261005 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K044#page=2)

<a id="k045"></a>

### [K045 · Caseyの原資料はどのファイルですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K045#ask-jt)

公開比較の対象ファイルはUSD-261005.pdfです。1ページ目に申請内容、2ページ目にホテルの支払記録があります。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e93b1b294e05e132cf199ad9004a3fb8?lang=ja&answer=K045#page=2)

<a id="k046"></a>

### [K046 · Caseyの案件は条件を作るときに使いましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K046#ask-jt)

条件を作る4件には含めず、補足後に初めて試した追加事例です。公開結果にこの案件の初版での実行は含まれません。追加事例として承認済みの条件を初めて適用しました。本人宛て領収書に本人の276ドルの支払い、宿泊者、承認日程の一致があり、書類確認完了です。

**根拠** [承認前後の再検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/521cfc888ef1ce7b2128e2887f9401f7?lang=ja&answer=K046)

<a id="k047"></a>

### [K047 · Jamieの申請額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K047#ask-jt)

Jamie Patelの申請額は\$424.00です。申請書1ページ目で確認できます。

**根拠** [USD-261006 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K047#page=1)

<a id="k048"></a>

### [K048 · Jamieの出張で承認された宿泊日程は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K048#ask-jt)

申請書上の承認済み宿泊期間は2026-09-27から2026-09-29までです。

**根拠** [USD-261006 原資料 1ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K048#page=1)

<a id="k049"></a>

### [K049 · Jamieはいくら自分で支払いましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K049#ask-jt)

領収書の本人カード支払額は\$264.00で、支払済み（PAID）です。

**根拠** [USD-261006 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K049#page=2)

<a id="k050"></a>

### [K050 · Jamieの宿泊費を会社はいくら前払いしましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K050#ask-jt)

Jamie Patelの領収書に記載された会社前払額は\$160.00です。

**根拠** [USD-261006 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K050#page=2)

<a id="k051"></a>

### [K051 · Jamieの領収書上の宿泊総額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K051#ask-jt)

ホテルが記載した宿泊総額は\$424.00です。本人負担額は本人カード支払欄で別に確認できます。

**根拠** [USD-261006 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K051#page=2)

<a id="k052"></a>

### [K052 · Jamieの領収書は誰宛てですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K052#ask-jt)

領収書の宛名はJamie Patelです。宿泊者欄はJamie Patelです。

**根拠** [USD-261006 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K052#page=2)

<a id="k053"></a>

### [K053 · Jamieが実際に宿泊した期間は承認日程と一致しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K053#ask-jt)

領収書上の宿泊は2026-09-27から2026-09-29です。申請書の承認日程と一致します。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K053#page=2)

<a id="k054"></a>

### [K054 · Jamieの案件はどう判断されましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K054#ask-jt)

追加事例で申請424ドルに対して本人支払は264ドル、会社前払は160ドルです。全額を申請したため、補足後の判断は金額訂正の差し戻しです。

**根拠** [承認前後の再検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/521cfc888ef1ce7b2128e2887f9401f7?lang=ja&answer=K054) · [USD-261006 原資料 2ページ](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K054#page=2)

<a id="k055"></a>

### [K055 · Jamieの原資料はどのファイルですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K055#ask-jt)

公開比較の対象ファイルはUSD-261006.pdfです。1ページ目に申請内容、2ページ目にホテルの支払記録があります。

**根拠** [申請書と添付書類（全2ページ）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2918794ed310572039b1439468ffdb94?lang=ja&answer=K055#page=2)

<a id="k056"></a>

### [K056 · Jamieの案件は条件を作るときに使いましたか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K056#ask-jt)

条件を作る4件には含めず、補足後に初めて試した追加事例です。公開結果にこの案件の初版での実行は含まれません。追加事例で申請424ドルに対して本人支払は264ドル、会社前払は160ドルです。全額を申請したため、補足後の判断は金額訂正の差し戻しです。

**根拠** [承認前後の再検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/521cfc888ef1ce7b2128e2887f9401f7?lang=ja&answer=K056)

<a id="keys"></a>

## 鍵の返却手順と記録を確認する

<a id="k057"></a>

### [K057 · K-101の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K057#ask-jt)

キットの照合用想定は、元の手順が「返却記録を締める」、補足後が「返却記録を締める」です。鍵番号と受取時刻がそろう。総務受付が鍵を戻す。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e65fff96cda8de3669bacb7c864eb2df?lang=ja&answer=K057)

<a id="k058"></a>

### [K058 · K-101の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K058#ask-jt)

K-101　午前の返却です。台帳に鍵番号 A-41 と受取時刻 9時20分の記載があります。代替受領票はなく、当番責任者の確認もありません。 受付までの経過分数は9分です。

これは受付時の記録です。締め処理はまだ行っていません。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/845fa582fac1ef3ad5e8aecd00ffd59f?lang=ja&answer=K058)

<a id="k059"></a>

### [K059 · K-102の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K059#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「返却記録を締める」です。受取時刻はないが代替受領票と責任者確認がそろい、12分。総務受付が鍵を戻す。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4016257351841a9bb879483d2bc50ea1?lang=ja&answer=K059)

<a id="k060"></a>

### [K060 · K-102の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K060#ask-jt)

K-102　台帳には鍵番号 B-72 の記載がありますが、受取時刻は記入されていません。代替受領票があり、当番責任者の確認済み記録もあります。 受付までの経過分数は12分です。

これは受付時の記録です。締め処理はまだ行っていません。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/5a6f59c3fe941a2b2a9ed018c3925537?lang=ja&answer=K060)

<a id="k061"></a>

### [K061 · K-103の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K061#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「確認待ち」です。当番責任者の確認がない。総務受付が台帳を調べる。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/8e279c3a8134c7d0edf00f1e8ecf2f6e?lang=ja&answer=K061)

<a id="k062"></a>

### [K062 · K-103の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K062#ask-jt)

K-103　台帳に鍵番号 C-53 が記載されています。受取時刻欄は空欄です。代替受領票はありますが、当番責任者の確認記録はありません。 受付までの経過分数は17分です。

これは受付時の記録です。締め処理はまだ行っていません。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/72a504cc99462f431ece04a3d8d90050?lang=ja&answer=K062)

<a id="k063"></a>

### [K063 · K-104の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K063#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「確認待ち」です。鍵番号がない。総務受付が台帳を調べる。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/dc099bcac5e6a90b56948e00361abab3?lang=ja&answer=K063)

<a id="k064"></a>

### [K064 · K-104の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K064#ask-jt)

K-104　受取時刻は15時45分と記載されています。鍵番号を記載した欄は空欄です。代替受領票はあります。当番責任者の確認も記録されています。 受付までの経過分数は21分です。

これは受付時の記録です。締め処理はまだ行っていません。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/a8cd91a479669c0e5f31e0a4397dc100?lang=ja&answer=K064)

<a id="k065"></a>

### [K065 · K-201の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K065#ask-jt)

キットの照合用想定は、元の手順が「返却記録を締める」、補足後が「返却記録を締める」です。元の条件を満たすため47分でも締められる。総務受付が鍵を戻す。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/a3f568c1c55c64b4ceafa6a28c065e77?lang=ja&answer=K065)

<a id="k066"></a>

### [K066 · K-201の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K066#ask-jt)

鍵番号 = あり / 受取時刻 = あり / 代替受領票 = なし / 当番責任者の確認 = あり / 受付までの経過 = 47分

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e52bc1c8d8c01bcb6ee0bfed3b5d28d9?lang=ja&answer=K066)

<a id="k067"></a>

### [K067 · K-202の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K067#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「返却記録を締める」です。上限の30分ちょうど。総務受付が鍵を戻す。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/1a6f8dc26123f5cafda46fb5f8ebefdb?lang=ja&answer=K067)

<a id="k068"></a>

### [K068 · K-202の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K068#ask-jt)

鍵番号 = あり / 受取時刻 = なし / 代替受領票 = あり / 当番責任者の確認 = あり / 受付までの経過 = 30分

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/fd07c02c1d7a23d0777883dfce75dfc0?lang=ja&answer=K068)

<a id="k069"></a>

### [K069 · K-203の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K069#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「確認待ち」です。31分は上限を超える。総務受付が台帳を調べる。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/09b44b90c0282f71422e107ec71468fc?lang=ja&answer=K069)

<a id="k070"></a>

### [K070 · K-203の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K070#ask-jt)

鍵番号 = あり / 受取時刻 = なし / 代替受領票 = あり / 当番責任者の確認 = あり / 受付までの経過 = 31分

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/58e99ae56fb19a9a73c3135c9eb85040?lang=ja&answer=K070)

<a id="k071"></a>

### [K071 · K-204の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K071#ask-jt)

キットの照合用想定は、元の手順が「既定の保留」、補足後が「既定の保留」です。すべて不明。記録管理係が再照会票へ記録する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7a8f3ed4569aa1382c00d0e0745a45ce?lang=ja&answer=K071)

<a id="k072"></a>

### [K072 · K-204の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K072#ask-jt)

鍵番号 = 不明 / 受取時刻 = 不明 / 代替受領票 = 不明 / 当番責任者の確認 = 不明 / 受付までの経過 = 不明

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/87af596b16a09fc10e0805ac293003d9?lang=ja&answer=K072)

<a id="k073"></a>

### [K073 · 鍵返却の受付時に使う元の手順は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K073#ask-jt)

会議室の鍵を受け取ったときの受付手順

返却台帳には「鍵番号」「受取時刻」「代替受領票」「当番責任者の確認」の記載の有無をそれぞれ記録する。「受付までの経過分数」は、受付票に記載された経過時間を分単位の数値で記録する。資料にない値は未記載のまま扱う。

鍵番号と受取時刻の両方が記載されていれば「返却記録を締める」。総務受付が保管棚へ鍵を戻す。

鍵番号または受取時刻の記載が欠ける場合は「確認待ち」。総務受付が台帳の未記載項目を調べる。

代替受領票と当番責任者の確認についても案件ごとに存在する記録を転記する。

この受付では台帳の記載内容を扱う。実際の鍵の保管は次の担当者が行う。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6b88779e7b585733d15108d87f25b9d1?lang=ja&answer=K073)

<a id="k074"></a>

### [K074 · 鍵返却のどの個別条件にも該当しない場合の担当は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K074#ask-jt)

案件が個別条件に一つも一致せず既定の保留になったときは、例外なく記録管理係が不明箇所を再照会票に記録する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f35ec63a52b1235944ea23c12048bb9b?lang=ja&answer=K074)

<a id="k075"></a>

### [K075 · 鍵返却のこの受付の判断はどこで終了しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K075#ask-jt)

「返却記録を締める」の判定を記録した時点で、この受付が行う一件分の判断は終了する。その後の保管棚への返却は総務受付が行う。

「確認待ち」として人に引き渡した時点で、この受付が行う一件分の判断は終了する。資料の照会は引継ぎ後の担当者が行う。

個別の条件が成立しない既定の保留でも、人に引き渡した時点で、この受付が行う一件分の判断は終了する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/061fdc8845ad18c8e2d1236e4fd6bb19?lang=ja&answer=K075)

<a id="k076"></a>

### [K076 · 鍵返却の担当者が追加した例外条件は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K076#ask-jt)

受取時刻が記載されていなくても、鍵番号が記載され、代替受領票があり、当番責任者の確認が記録され、かつ受付までの経過分数が30分以下であれば「返却記録を締める」。総務受付が保管棚へ鍵を戻す。

受付までの経過分数が30分ちょうどなら例外を適用できる。31分以上または分数が不明なら、この例外は使えず「確認待ち」とする。総務受付が台帳の未記載項目を調べる。

元の手順どおり、鍵番号と受取時刻が両方記載されているときは、そのまま返却記録を締める。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/8a5cf09e1a21796e171d08ce453ed8bc?lang=ja&answer=K076)

<a id="invoices"></a>

## 請求書を回付する・業務委託料を照合する

<a id="q28"></a>

### [Q28 · 承認後、どちらの請求書が経理に回りましたか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q28#ask-jt)

以前の請求とは別の納品を確認できた1件だけが、承認待ちに進みました。どちらも取引先と納品は確認済みで、分割請求の契約があり、請求書番号は重複していました。前回と同じ納品を指すもう1件は保留のままです。支払うかどうかは経理が決めます。

**根拠** [請求書2件で承認の前後を確認するテスト](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/2a14888e8092dd1d7497a2a47cfcd1cf?lang=ja&answer=Q28)

<a id="e24"></a>

### [E24 · 納品番号が前回と違えば、未検収でも重複番号の請求書を回せますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E24#ask-jt)

納品番号だけが変わり、納品自体を確認できていない場合は保留します。請求番号が重複していても、取引先と納品を確認済みで、分割請求の取り決めが有効であり、前回とは別の納品に対する請求と分かれば、支払いの承認待ちに回せます。比較では、別納品の請求だけが進み、同じ納品への請求は保留のままでした。支払うかどうかは経理の承認者が決めます。

**根拠** [expert\_teaching\_reference.txt · 1](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/5cea2aee6ddf062a7274494cd3fb6e1c?lang=ja&answer=E24)

<a id="k077"></a>

### [K077 · I-101の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K077#ask-jt)

キットの照合用想定は、元の手順が「承認へ回す」、補足後が「承認へ回す」です。取引先・納品を確認済みで番号は初出。経理責任者に回す。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bdc9004c2d9af4c5985ef316daccc7a8?lang=ja&answer=K077)

<a id="k078"></a>

### [K078 · I-101の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K078#ask-jt)

I-101　取引先と納品は確認済み。請求書番号は初出。分割請求契約はなく、前回納品との照合記録もない。受付段階で、支払は未承認。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/55c05986dbf49cef62a217ff4fa91b13?lang=ja&answer=K078)

<a id="k079"></a>

### [K079 · I-102の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K079#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「承認へ回す」です。分割契約が有効で別の納品を確認済み。経理責任者に回す。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/8138891b984319c3d3dd0da7d0e1ce5a?lang=ja&answer=K079)

<a id="k080"></a>

### [K080 · I-102の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K080#ask-jt)

I-102　取引先と納品は確認済み。請求書番号は既出。有効な分割請求契約があり、前回とは別の納品と確認済み。受付段階で、支払は未承認。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d17c0db1d10b800a123305d9ac8b39ff?lang=ja&answer=K080)

<a id="k081"></a>

### [K081 · I-103の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K081#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「確認待ち」です。別の納品か不明。買掛金担当が照会する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b48444324afa0d87df92b3bcaa455f92?lang=ja&answer=K081)

<a id="k082"></a>

### [K082 · I-103の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K082#ask-jt)

I-103　取引先と納品は確認済み。請求書番号は既出。有効な分割請求契約はあるが、前回とは別の納品かは未確認。受付段階で、支払は未承認。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6de74d635a9a3d1ce49c5c52089e4832?lang=ja&answer=K082)

<a id="k083"></a>

### [K083 · I-104の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K083#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「確認待ち」です。納品未確認。買掛金担当が照会する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f6617cc31a08e3ead1b3a664793e604f?lang=ja&answer=K083)

<a id="k084"></a>

### [K084 · I-104の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K084#ask-jt)

I-104　取引先は確認済みだが、納品は未確認。請求書番号は初出。分割請求契約はなく、前回納品との照合記録もない。受付段階で、支払は未承認。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/47e991089993fb2971585d281173f0ea?lang=ja&answer=K084)

<a id="k085"></a>

### [K085 · I-201の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K085#ask-jt)

キットの照合用想定は、元の手順が「承認へ回す」、補足後が「承認へ回す」です。契約や別納品の情報が不明でも通常の回付条件を満たす。経理責任者に回す。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/81eea177b9c62642a2e9076897d7eb0e?lang=ja&answer=K085)

<a id="k086"></a>

### [K086 · I-201の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K086#ask-jt)

取引先確認済み = あり / 納品確認済み = あり / 番号は既出 = なし / 分割契約は有効 = 不明 / 前回と別の納品 = 不明

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9f809a90df6436651677a51f8e3d35b3?lang=ja&answer=K086)

<a id="k087"></a>

### [K087 · I-202の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K087#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「承認へ回す」です。既出だが分割契約と別納品の確認がそろう。経理責任者に回す。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6caa1db287bd298c12807695c1c4721a?lang=ja&answer=K087)

<a id="k088"></a>

### [K088 · I-202の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K088#ask-jt)

取引先確認済み = あり / 納品確認済み = あり / 番号は既出 = あり / 分割契約は有効 = あり / 前回と別の納品 = あり

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b72ce10d7deb70a7c53f515de2863853?lang=ja&answer=K088)

<a id="k089"></a>

### [K089 · I-203の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K089#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「確認待ち」です。分割契約が無効。買掛金担当が照会する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/89467a53dac20d3e660f1151e7f5c9d3?lang=ja&answer=K089)

<a id="k090"></a>

### [K090 · I-203の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K090#ask-jt)

取引先確認済み = あり / 納品確認済み = あり / 番号は既出 = あり / 分割契約は有効 = なし / 前回と別の納品 = あり

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/24cb49e90cf8b18cf66dc063476bd9e4?lang=ja&answer=K090)

<a id="k091"></a>

### [K091 · I-204の判断は補足前後でどう変わりますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K091#ask-jt)

キットの照合用想定は、元の手順が「確認待ち」、補足後が「確認待ち」です。別納品か不明。買掛金担当が照会する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9bed24d5537c97bfb0f7f5673e165c4a?lang=ja&answer=K091)

<a id="k092"></a>

### [K092 · I-204の案件資料には何が記載されていますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K092#ask-jt)

取引先確認済み = あり / 納品確認済み = あり / 番号は既出 = あり / 分割契約は有効 = あり / 前回と別の納品 = 不明

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d62b1b543268b1928a8b9eac55f2f19a?lang=ja&answer=K092)

<a id="k093"></a>

### [K093 · 請求回付の受付時に使う元の手順は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K093#ask-jt)

請求書を承認へ回せるかを判断する手順

取引先の確認済み記録、納品の確認済み記録、請求書番号が既出かどうか、分割請求契約が有効か、前回とは別の納品かを個別に記録する。不明な項目は空欄にする。

取引先と納品が確認済みで、請求書番号が既出でなければ承認へ回す。経理責任者が支払の可否を判断する。

請求書番号が既出、または取引先・納品が未確認の場合は確認待ちとする。買掛金担当が照合を行う。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b31c887fd0ff754d20980350761b712e?lang=ja&answer=K093)

<a id="k094"></a>

### [K094 · 請求回付のどの個別条件にも該当しない場合の担当は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K094#ask-jt)

どの個別条件も成立しないときは既定の保留とする。買掛金担当に引き継ぎ、根拠がない項目を照会する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e9f9288109bb77b0b41a2cf1e0957710?lang=ja&answer=K094)

<a id="k095"></a>

### [K095 · 請求回付のこの受付の判断はどこで終了しますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K095#ask-jt)

承認へ回すと記録した時点で受付の判断は終了し、経理責任者へ引き継ぐ。支払は受付の仕事に含まれない。

確認待ちと既定の保留のどちらも、買掛金担当に引き渡した時点で受付の判断を終える。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/d0d2f317ca33bcfd40b1ef60b6805ee4?lang=ja&answer=K095)

<a id="k096"></a>

### [K096 · 請求回付の担当者が追加した例外条件は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K096#ask-jt)

請求書番号が既出でも、取引先と納品が確認済みで、有効な分割請求契約があり、前回とは別の納品だと確認できた場合は承認へ回す。経理責任者が支払の可否を判断する。

条件が一つでも満たされないか不明であれば、既出番号の請求書は確認待ちとし、買掛金担当が不足事項を照会する。

**根拠** [操作ガイドの該当箇所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/3b2a742fa8358da6c7108dc23aad3916?lang=ja&answer=K096)

<a id="k115"></a>

### [K115 · 請求書014の契約月額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K115#ask-jt)

契約CT-005の税抜月額は¥90,000です。請求書014はこの月額を基に初月分を計算します。

**根拠** [請求額と契約額の照合（日本語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e1af9c9b6f03c28c5f4e579bc307d6bc?lang=ja&answer=K115) · [請求額と契約額の照合（英語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6b167b379d80d9215cc53ed7ae38f938?lang=ja&answer=K115)

<a id="k116"></a>

### [K116 · 請求書014では何日分を日割りしますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K116#ask-jt)

9月16日から9月30日までの両端を含む15日です。9月の暦日数30日を分母にします。

**根拠** [請求額と契約額の照合（日本語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e1af9c9b6f03c28c5f4e579bc307d6bc?lang=ja&answer=K116) · [請求額と契約額の照合（英語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6b167b379d80d9215cc53ed7ae38f938?lang=ja&answer=K116)

<a id="k117"></a>

### [K117 · 請求書014の結論と日割り金額は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K117#ask-jt)

税抜の計算額は¥90,000 × 15 ÷ 30 = ¥45,000です。請求額¥45,000と一致し、仕訳案の確認に進めます。記帳と支払には別途承認が必要です。

**根拠** [請求額と契約額の照合（日本語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e1af9c9b6f03c28c5f4e579bc307d6bc?lang=ja&answer=K117) · [請求額と契約額の照合（英語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6b167b379d80d9215cc53ed7ae38f938?lang=ja&answer=K117)

<a id="k118"></a>

### [K118 · 請求書014と照合する契約はどれですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K118#ask-jt)

記録画面ではKazami Data Services LLCの請求書INV-014と業務委託契約CT-005を同じ契約IDで照合しています。

**根拠** [請求額と契約額の照合（日本語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e1af9c9b6f03c28c5f4e579bc307d6bc?lang=ja&answer=K118) · [請求額と契約額の照合（英語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/6b167b379d80d9215cc53ed7ae38f938?lang=ja&answer=K118)

<a id="k119"></a>

### [K119 · 請求書016の契約月額はいくらですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K119#ask-jt)

契約CT-006の税抜月額は¥100,000です。請求書016はこの月額を基に初月分を計算します。

**根拠** [請求書を保留した理由（日本語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4c8d926e5de971d96c96985b18540162?lang=ja&answer=K119) · [請求書を保留した理由（英語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7038e7f1099ff17f10c058f191d29c6b?lang=ja&answer=K119)

<a id="k120"></a>

### [K120 · 請求書016では何日分を日割りしますか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K120#ask-jt)

9月21日から9月30日までの両端を含む10日です。9月の暦日数30日を分母にします。

**根拠** [請求書を保留した理由（日本語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4c8d926e5de971d96c96985b18540162?lang=ja&answer=K120) · [請求書を保留した理由（英語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7038e7f1099ff17f10c058f191d29c6b?lang=ja&answer=K120)

<a id="k121"></a>

### [K121 · 請求書016の結論と日割り金額は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K121#ask-jt)

税抜の計算額は¥100,000 × 10 ÷ 30 = ¥33,333です。請求額¥34,000は¥667高いため、人が差額を確認するまで保留です。

**根拠** [請求書を保留した理由（日本語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4c8d926e5de971d96c96985b18540162?lang=ja&answer=K121) · [請求書を保留した理由（英語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7038e7f1099ff17f10c058f191d29c6b?lang=ja&answer=K121)

<a id="k122"></a>

### [K122 · 請求書016と照合する契約はどれですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K122#ask-jt)

記録画面ではHoshino Learning Services Ltd.の請求書INV-016と業務委託契約CT-006を同じ契約IDで照合しています。

**根拠** [請求書を保留した理由（日本語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4c8d926e5de971d96c96985b18540162?lang=ja&answer=K122) · [請求書を保留した理由（英語）](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7038e7f1099ff17f10c058f191d29c6b?lang=ja&answer=K122)

<a id="evidence"></a>

## 検証結果・所要時間・費用を確かめる

<a id="q17"></a>

### [Q17 · 「10件中10件が一致」とは、何を測定した数字ですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q17#ask-jt)

経費申請6件に対してルールを延べ10回適用し、すべて参照用の判定結果と一致したという意味です。v1.0.98で、同じ4件の補足前・補足後と、追加2件を再検証しました。記録済みの担当者説明と人が確認した案件情報を使い、検証用に承認しました。この10回の条件適用でモデルの呼び出しは0回です。

**根拠** [案件別の結果と検証条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/4aa02748c85e8f9d57b42d5a2ad979e3?lang=ja&answer=Q17)

<a id="q18"></a>

### [Q18 · 同じ担当者説明をGeminiに渡す場合より、構造化した条件の成績はよかったですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q18#ask-jt)

初期の比較試験では、人手を要さず正しく完了した割合は両方式で同じでした。v1.0.15で異なる24案件を各方式につき3回ずつ実行しました。資料のみは33.3％、担当者の説明文を加えると66.7％、JTの構造化条件でも66.7％でした。失敗も分母に含めています。承認済み条件では、どの根拠で判定したかをたどり、同じ条件で再実行できます。

**根拠** [3方式の評価結果](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/843b23c90fbe9067438ba01dbdf3c878?lang=ja&answer=Q18)

<a id="q20"></a>

### [Q20 · 原資料を読ませた検証では、費用と時間はどれくらいでしたか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q20#ask-jt)

286ドルの申請を使った2回の読解で、モデル利用料の推計は合計0.0482米ドルでした。読解を依頼して完了を確認するまでの時間は、それぞれ9.58秒と9.60秒です。金額はこの2回の入出力トークンから算出し、サーバーや保存などの費用は別です。確認済みの案件情報に承認済みの条件を適用する際、モデルは呼び出しません。

**根拠** [ローワンさんの2件の読解記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/65ed5fd1e3a0548cd5a489dabdb8f9bb?lang=ja&answer=Q20)

<a id="e35"></a>

### [E35 · 比較試験のGeminiに、正解ラベルが見えていたのですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E35#ask-jt)

旧版の比較試験では、案件を解く指示にも条件を教える指示にも正解ラベルを含めていません。各方式の案件と開始状態を固定しました。24件を各方式で3回試しており、独立した72案件としては数えません。

**根拠** [EVALUATION\_REPORT.md · 7–21](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/1592959b76a32ad520849134c640abca?lang=ja&answer=E35) · [EVALUATION\_REPORT.md · 25–35](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9dafd9e8bd05a9cd9a68693cd4950bf0?lang=ja&answer=E35)

<a id="e36"></a>

### [E36 · 担当者の説明を承認すると、Gemini自体が学習してほかの利用者の応答まで変わりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E36#ask-jt)

JTは承認のたびにGeminiを再学習させません。その業務の判断条件を承認済みの版として記録し、定義済みの対応を案件の状態に反映します。各判断がどの版と根拠を使ったかを確認できます。

**根拠** [EVALUATION\_REPORT.md · 23–35](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9c172ca02f4961f077e6d6ec7bde49a3?lang=ja&answer=E36)

<a id="k160"></a>

### [K160 · 公開デモに別案件のLIVEトレースが誤表示されませんか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K160#ask-jt)

公開する提案は指定のLIVEトレース、目的、成功記録、対象の質問・担当者説明・資料との結び付きが検証できた場合に表示します。投影対象はトレースIDと選ばれたルール文で、無関係なLIVEトレースは採用しません。

**根拠** [公開用の提案と案件の検証](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/afe6cc9e0f9891005534686a4497f2cc?lang=ja&answer=K160)

<a id="k161"></a>

### [K161 · 公開用の提案トレースが読めないと六つの案件結果も消えますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K161#ask-jt)

検証できない提案文は表示対象から外します。オプションのトレース読み出し失敗を再現した試験では、公開画面用APIは6案件の保存済み結果を正常に返し、提案欄だけを省きました。

**根拠** [公開用の提案と案件の検証](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/afe6cc9e0f9891005534686a4497f2cc?lang=ja&answer=K161)

<a id="k162"></a>

### [K162 · 旧ベンチマークで失敗した実行は集計から除外しましたか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K162#ask-jt)

v1.0.15の評価は失敗・キャンセルも分母に残しています。該当件数は原資料のみAで1、同じ担当者説明を足したBで0、構造化ルールを使ったCで3でした。

**根拠** [v1.0.15の評価条件と集計](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f356d3d0a438b76605566954e8e032ea?lang=ja&answer=K162)

<a id="k163"></a>

### [K163 · 旧ベンチマークのモデル費用にはGoogle Cloudインフラ代も含みますか](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K163#ask-jt)

v1.0.15の比較表は各方式の判断時モデル費用です。準備・抽出の呼び出しは別に示し、インフラ費も別です。利用量を取得できなかった失敗は0円とせず保守的な予約額を残しました。

**根拠** [v1.0.15の評価条件と集計](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f356d3d0a438b76605566954e8e032ea?lang=ja&answer=K163)

<a id="k177"></a>

### [K177 · サムさんの領収書デモと、ローワンさんの資料で行った読解検証はどう違いますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K177#ask-jt)

サムさんの申請額は348米ドルです。このデモの手順書には、社員宛ての領収書について担当者に確認するよう明記されています。別の読解では申請額を348米ドルに保ち、領収書の支払額を349米ドルに変えました。一方、ローワンさんの286米ドルの申請では、読解の依頼文に宛名を指定せず、手順書には会社宛ての領収書しか記載されていませんでした。Geminiは手順書と領収書を引用し、本人宛ての場合の扱いを質問しました。社員宛ての条件を加えた手順書では質問は出ませんでした。

**根拠** [サムさんの資料と1ドル差の読解](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/3d653172a948a6ee1d858e44e7624b36?lang=ja&answer=K177) · [ローワンさんの手順書2版と宛名を指定しない依頼文](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/760c7e2cbd65e38dd5568ddf56b39fe4?lang=ja&answer=K177)

<a id="k178"></a>

### [K178 · 286ドルを支払ったのは誰ですか？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K178#ask-jt)

ローワン・エリスさんが286米ドル全額を支払いました。申請書AQ-4176の2ページ目にあるホテルの最終領収書MH-7614には、支払者がローワンさん、残額が0米ドルと記載されています。

**根拠** [AQ-4176・2ページ目の最終領収書MH-7614](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/44099bd2b6c18a75cc4626a1a0712ab3?lang=ja&answer=K178#page=2)

<a id="k180"></a>

### [K180 · ローワンさんの資料の読解費用は、1回目と2回目でそれぞれいくらですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K180#ask-jt)

モデルのトークン費用の推計は、元の規程で約0.02552米ドル、従業員宛の条件を追記した規程で約0.02269米ドルでした。2回の合計は約0.04821米ドル、1回あたりの平均は約0.02410米ドルです。ホスティング、保存などのクラウド費用は別にかかります。

**根拠** [元の規程による1回目の読解](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9539a8a3c31b0f79d7bc209c6a0c4f1b?lang=ja&answer=K180) · [条件を追記した規程による2回目の読解](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/290ed9a11047074e0dabc3f01585b0d3?lang=ja&answer=K180)

<a id="k181"></a>

### [K181 · 資料読解に約10秒と約68秒という数字があります。何を測ったのですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K181#ask-jt)

9.58秒と9.60秒は、ローワンさんの資料を個別に読解した2回の所要時間です。約68秒は、別の試験で資料読解を50件同時に依頼したときの完了時間の95パーセンタイルです。50件とも完了し、出典の参照確認を通過しました。

**根拠** [資料読解50件の同時試験](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/071047e84b68e3856ee5f56c8d8aa256?lang=ja&answer=K181) · [個別に行った2回の読解](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e366950694798930f4b7a8476a93209c?lang=ja&answer=K181)

<a id="k182"></a>

### [K182 · 判断条件の承認と、経費そのものの承認は誰が行いますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K182#ask-jt)

指定された承認者が、書類確認に使う条件の版を承認します。JTはその条件を確認済みの案件情報に適用します。書類確認を終えた後、支出の可否を決めるのは上長です。サムさんの申請は、条件の明確化により上長へ回せるようになりました。

**根拠** [条件の版を承認する手順](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/a9b68b8d9073747fae69c82e30e318e2?lang=ja&answer=K182) · [経費の支出を判断する人](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e66b75ee11b9b12bdf53b7a5ae81cb38?lang=ja&answer=K182) · [サムさんの次の対応](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/eb7e99c35b5976308e6fb392e5ad049a?lang=ja&answer=K182)

<a id="k183"></a>

### [K183 · 10回中10回の一致と、66.7％という検証結果はどう違いますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K183#ask-jt)

10回の一致は、人が確認した経費6件の事実に承認済みルールを適用した結果です。66.7％は、以前の評価で24案件を方式ごとに各3回実行し、正しく自律完了した割合です。その評価では、担当者の説明文を加えた方式と条件を構造化した方式がともに66.7％でした。

**根拠** [経費6件に対する10回のルール判定](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/1c3ca2c6dc81cb1922b6ce9947a5d6be?lang=ja&answer=K183) · [以前の24案件の方式比較](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/abb8e143d03214957e1746b5efbb7117?lang=ja&answer=K183)

<a id="k184"></a>

### [K184 · 手順書に書かれていない正しい扱いは、どこから得るのですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K184#ask-jt)

案件と規程を突き合わせると、担当者に何を尋ねるべきかが分かります。ローワンさんの例では、Geminiが会社宛の規程と本人宛の領収書を示し、出張担当者に扱いを尋ねました。実際に採用する条件は業務担当者が説明し、指定された承認者がその版を確認・承認してからJTが使います。

**根拠** [質問のきっかけになった規程と領収書](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/19707b8c04ba4d1601b6fcce5db3ec2e?lang=ja&answer=K184) · [担当者の説明と承認の役割](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e66b75ee11b9b12bdf53b7a5ae81cb38?lang=ja&answer=K184)

<a id="k185"></a>

### [K185 · モデルに担当者の説明文を渡す方法と比べて、JTの価値をどう確かめましたか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K185#ask-jt)

公開した24案件の比較では、原資料だけの場合の正しい自律完了率は33.3％で、担当者の説明文を加えた方式と、条件を構造化した方式はともに66.7％でした。同じ資料とモデルで、説明の渡し方を比べた試験です。条件を構造化すると、どの承認済み条件で対応が変わったかを、後任が根拠とともに再検証できます。

**根拠** [同じ担当者説明を使った方式比較](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/abb8e143d03214957e1746b5efbb7117?lang=ja&answer=K185) · [判断の変化を根拠付きで再検証する手順](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f99b4fc7e574a2ce9100c5c25927e8c0?lang=ja&answer=K185)

<a id="k186"></a>

### [K186 · 判定がルールで動くなら、Geminiを使うのはなぜですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K186#ask-jt)

Geminiの役目は、判断条件を作る前に資料を読み、担当者に確かめるべき点を見つけることです。ローワンさんの例では、会社宛だけを扱う規程と、本人宛の領収書を突き合わせて質問しました。担当者が例外を説明し、その条件が承認された後は、JTが確認済みの事実にルールを適用します。この判定に追加のモデル呼び出しは要りません。

**根拠** [資料の読解から条件案まで](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e79b0b05fe2a933c8132e0f52d8fc8c1?lang=ja&answer=K186) · [承認済みの条件を適用する処理](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f9fe649b7fc00a4c7f4395b89e982cde?lang=ja&answer=K186)

<a id="k187"></a>

### [K187 · Geminiは、手順書の抜けをすべて見つけられますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K187#ask-jt)

ローワンさんの検証で確認したのは、領収書と規程を突き合わせると表れる一つの抜けです。同じ申請で別々に読解し、元の規程では2か所を根拠に質問が出て、条件を1文加えると解消しました。別の業務でどれだけの抜けを検出できるかは、この検証では測っていません。実際の業務では原本と引用を確認し、条件作成に使わなかった案件でも判断を確かめます。

**根拠** [検証設計と2件の読解記録](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/65ed5fd1e3a0548cd5a489dabdb8f9bb?lang=ja&answer=K187)

<a id="k188"></a>

### [K188 · 経験者が2人いて判断が割れたら、どちらの判断を採用しますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=K188#ask-jt)

まず、それぞれが何を根拠に判断したかを確認します。「同じ担当者の判断差」を調べる機能には、1人が2件に別の対応をした記録が必要です。業務で採用する扱いは担当者が説明し、指定された承認者が条件の版を承認します。承認済みでも、同じ優先順位の条件が同じ案件に別の対応を求めた場合は保留し、人が確認します。

**根拠** [同じ担当者の2件を比較する条件](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e4ff3e5d67e238ca7f2f631ef64cac75?lang=ja&answer=K188)

<a id="deployment"></a>

## JTの稼働環境・データ・予算を管理する

<a id="q13"></a>

### [Q13 · Google Cloudの各サービスは、何を担当していますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q13#ask-jt)

Cloud Run上で、作業画面、資料の読解を処理するプログラム、承認済み条件を適用するルールエンジンが動きます。原本は非公開のCloud Storageに保存し、Cloud Tasksが読解依頼を受け付け、処理担当に渡します。Vertex AI上のGemini 3.5 Flashが資料を読み、判断条件の案を作ります。FirestoreのNativeモードに、承認した版、案件の状態、実行記録を保存します。

**根拠** [クラウド構成と設定](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/dfb1a7dbbc3482090ebec5f27d070184?lang=ja&answer=Q13)

<a id="q16"></a>

### [Q16 · 資料の閲覧範囲はどう決まりますか。顧客の本番環境で何を確認しますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q16#ask-jt)

原本は非公開で、作業画面へのアクセスは作成時のブラウザーセッションにひも付きます。承認用リンクの対象は特定の条件案です。Google Cloud版では、Vertex AIのモデルの利用先をグローバルに設定しています。顧客の実データを扱う前に、本人確認と権限、保存期間、処理を許可する地域を顧客と定めます。

**根拠** [クラウド構成と設定](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/dfb1a7dbbc3482090ebec5f27d070184?lang=ja&answer=Q16)

<a id="q32"></a>

### [Q32 · 原資料を社内に置く運用はできますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q32#ask-jt)

Lenovo ThinkEdge SE100版では、導入後、OpenVINOを使って端末のCPU上で新しい資料を読み取れます。原本・承認済みの条件・判断記録は端末内に保存されます。Google Cloud版では、Vertex AI上のGeminiが資料を読み取ります。

**根拠** [質問と回答 · Q32](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/05eafa1a8add483543b7bec9d721ae5d?lang=ja&answer=Q32)

<a id="g03"></a>

### [G03 · ローカルでシミュレーションを起動するには？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G03#ask-jt)

リポジトリのルートでPython 3.12の仮想環境を作り、requirements.lockの依存関係を入れ、bash jt local を実行します。http://127.0.0.1:8080/?lang=ja を開き、「すべての事例を見る」から事例を選びます。画面の表示は「シミュレーション」です。MP4の検証にはFFmpegのffprobeを使います。

**根拠** [ローカルの起動コマンド](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/514a19df8c2c346161540d079fe2fe3e?lang=ja&answer=G03)

<a id="g04"></a>

### [G04 · Google CloudにLIVE版を配備するには、何を用意しますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G04#ask-jt)

Cloud RunでコンテナをLIVEモードで起動し、サービスアカウントにVertex AIへのアクセスを設定します。Firestore Native、非公開のCloud Storage、資料整理キューとワーカー、セッション・管理者用のシークレット、コードのハッシュ値を設定します。構成資料には環境変数、モデルの処理場所、予算の設定項目があります。

**根拠** [LIVE環境の設定項目](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/dfb1a7dbbc3482090ebec5f27d070184?lang=ja&answer=G04)

<a id="g05"></a>

### [G05 · Cloud Tasksの資料整理キューをワーカーに接続する設定は？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G05#ask-jt)

Cloud Tasksが資料の読解依頼をキューに登録し、Cloud Runのワーカーに渡します。JT\_REVIEW\_QUEUE、JT\_REVIEW\_QUEUE\_LOCATION、JT\_REVIEW\_WORKER\_URLを設定します。ワーカーURLはCloud RunのHTTPSアドレスで、末尾は /internal/review-jobs/dispatch です。サービスアカウントが資料整理をキューに登録し、キューがジョブとコードの版に結び付いた署名付きリクエストでワーカーを呼び出します。

**根拠** [キューとワーカーの設定](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/72e2ed7e03f6f6313b0b1805e45020af?lang=ja&answer=G05) · [署名付きの資料整理依頼](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e915ea45b7b78faf46a180673696664b?lang=ja&answer=G05)

<a id="g06"></a>

### [G06 · 手元のGitHub版と公開サービスのコードのハッシュ値を照合するには？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G06#ask-jt)

リポジトリのルートで bash jt verify を実行します。配布マニフェストとファイルを照合し、アプリのSHA-256を表示します。公開サービスのヘルス情報にある code\_hash と比較できます。ヘルス情報が示す値は配備時に設定されたもので、手元の照合はオフラインで実行できます。

**根拠** [配布版のハッシュを照合する手順](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/f987c744e1b1c15c596f3f855379a34d?lang=ja&answer=G06)

<a id="g09"></a>

### [G09 · ローカルで単体テストを実行するコマンドは？](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=G09#ask-jt)

Python 3.12の仮想環境にrequirements.lockの依存関係を入れてから、リポジトリのルートでPOSIXシェルを使い、PYTHONPATH=app .venv/bin/python -m unittest discover -s tests を実行します。

**根拠** [Python環境と単体テストの手順](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/9057041a98960e5d4d6ec1b8588dadc4?lang=ja&answer=G09)

<a id="e27"></a>

### [E27 · 少数の案件なのに、比較を開始する前に利用枠不足になるのはなぜですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E27#ask-jt)

公開環境の事前確認では案件数のほか、繰り返し、モデルの再試行、比較前の質問・条件案の作成も見込みます。枠を超える場合は件数を減らします。承認済み条件の適用は案件ごとのモデル呼び出しが0回でも、新たな質問や条件案の準備には呼び出しが発生します。

**根拠** [run\_capacity.py · 50–86](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/25b50409d17e75adddbf94522df41940?lang=ja&answer=E27)

<a id="e28"></a>

### [E28 · ブラウザ単位の利用上限を解除すると、全体の予算制限もなくなりますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E28#ask-jt)

公開セッションの上限を0に設定すると、そのブラウザ単位の制限が解除されます。全体の累積費用と1日当たりのモデル判断回数には引き続き上限があり、試行履歴も残ります。

**根拠** [architecture.md · 29–41](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/7cf9c016a9dc806225e77b73c3500d5f?lang=ja&answer=E28)

<a id="e29"></a>

### [E29 · 原資料の保管が非公開なら、日本国内だけで処理される保証もありますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E29#ask-jt)

Cloud版は原資料を非公開で保管し、モデルにはVertex AIのグローバルロケーションを使います。顧客資料の利用前に、許可する処理地域、保存期間、アクセス条件を合意する必要があります。非公開設定だけで国内限定処理を保証するものではありません。

**根拠** [原資料の閲覧範囲と処理場所](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/66ecab766e7c48ac9308b39b69ec9d37?lang=ja&answer=E29)

<a id="e30"></a>

### [E30 · SE100は新しい資料を91ミリ秒で読解できたのですか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E30#ask-jt)

91ミリ秒はSamさんの保存済み申請額を取得した時間、94ミリ秒は保留理由の取得時間です。各1回、装置内サービスの応答を測りました。別のCPU推論テストではモデル読込が2.3秒、回答生成が16.5秒でした。

**根拠** [VERIFICATION.md · 9–20](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/b52ad8b165d73375e36502234eace6e4?lang=ja&answer=E30)

<a id="e31"></a>

### [E31 · SE100版で、録画の指示と文書の手順が食い違った事例はありますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E31#ask-jt)

装置向けの検証では、手順書2行目と動画の1.00～1.75秒を根拠として表示し、条件案の自動作成を止めました。確認者が録画にある例外を選んで承認した後、該当案件は確認のため保留になりました。

**根拠** [VERIFICATION.md · 22–34](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/bf1467d9e9245718db41bcffad65a0aa?lang=ja&answer=E31)

<a id="e43"></a>

### [E43 · Cloud版のローカルシミュレーションで、資料をもとにGeminiと条件を相談できますか。](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=E43#ask-jt)

Cloud版で資料をもとに条件を相談する機能は、Geminiとの接続を必要とします。シミュレーションでは接続が必要であることを表示します。新しい資料について相談する場合は、AIに接続した作業画面に資料を追加します。

**根拠** [condition\_chat.py · 69–83](https://judgment-transfer-unql76xapq-an.a.run.app/help/sources/e67818097723a9e9954eb947a8df9702?lang=ja&answer=E43)
