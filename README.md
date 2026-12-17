# AI Debate

Qwen と ChatGPT のWeb画面を開き、同じテーマを投げて回答を並べて表示する実験用アプリです。

> **注意:** Web画面の自動操作は各サービスの画面変更で動かなくなることがあります。API連携ではなく、ログインも利用者がブラウザ上で手動で行います。CAPTCHAやログイン制限を回避する機能はありません。各サービスの利用規約・ポリシーを確認して使ってください。

## 起動方法（GitHub Codespaces）

1. このリポジトリを開き、**Code → Codespaces → Create codespace on main** を選択。
2. Codespaces のターミナルで次を実行。

```bash
bash start.sh
```

3. Codespaces の **Ports** タブで、ポート **6080** を開く。noVNC画面が表示される。
4. noVNC画面内のChromiumで ChatGPT と Qwen に手動ログインする。
5. ポート **5000** を開くと操作画面が表示される。

初回はPlaywright用Chromiumのインストールに少し時間がかかります。

## 使い方

- 「ブラウザを開く」でChatGPT/Qwenのタブを開きます。
- 両方に手動ログインします。
- テーマを入力して「両方に送信」を押します。
- 画面下の回答欄には、取得できた場合に回答が表示されます。取得に失敗した場合も、noVNC側のブラウザで回答を確認できます。

## 大事なこと

- ログイン情報やCookieをアプリに入力しないでください。
- `browser-profile/` にログイン状態が保存されます。共有Codespaceでは使わず、Gitには絶対に追加しないでください。
- UI変更により送信・回答取得が失敗する場合があります。その場合はブラウザ画面から手動操作してください。
- Codespacesを停止するとブラウザも停止します。永続化の保証はありません。


## ブラウザだけで使う簡易モード

Codespacesなどの開発環境を使えない場合は、リポジトリ直下の `index.html` をGitHub Pagesで公開できます。このモードはAPIキー・ローカル開発環境・ターミナルを必要としません。

1. リポジトリの **Settings → Pages** を開きます。
2. **Build and deployment** の **Source** を `Deploy from a branch` にします。
3. Branchを `main`、Folderを `/(root)` にして **Save** します。
4. 公開されたサイトを開きます（通常は `https://poyo-poyotarou.github.io/ai-debete/`）。

この簡易モードでは、指示文の作成・コピーと対談ログの管理をページが行います。ChatGPT / Qwenへの送信と回答の貼り付けは手動です。会話ログは利用中のブラウザ内に保存され、サイトのサーバーへ送信されません。

**注意:** GitHub Pagesで公開したページはインターネット上で公開されます。ページにAPIキー、パスワード、個人情報などを入力しないでください。対談ログはこのページのブラウザ内にだけ保存されます。


### noVNCポートのセキュリティ

CodespacesでPython版を使う場合、ポート **6080（noVNC）は必ず Private のまま**にしてください。Publicにすると、ブラウザ画面やログイン済みアカウントを第三者に操作されるおそれがあります。Quick TunnelなどでnoVNCをインターネットへ無認証公開しないでください。
