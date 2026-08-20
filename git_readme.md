# Andrew's Mac Git & SSH Multi-Account Configuration Guide
> **Note for AI Assistant**: Read this file to instantly understand how Andrew's Git identities and SSH profiles are configured on this Mac.

本文件旨在為 AI 助手提供 Andrew 在此 Mac 上的 Git 與 SSH 多帳號配置脈絡，以便在全新專案或對話中快速重建上下文。

---

## 1. Git 身分與配置 (Git Identities)

Andrew 的全域配置中，預設使用者身分為：
* **預設姓名 (Name)**: `Andrew Lee`
* **預設信箱 (Email)**: `lee.mailto@icloud.com`

### 📂 動態目錄載入 (Conditional IncludeIf)
全域 `~/.gitconfig` 中配置了 `includeIf`，會根據專案目錄路徑自動載入對應的 Git 信箱：
1. **路徑符合 `/Users/yiching/repo05/alntu2/`**：
   * 載入配置：`~/.gitconfig-alntu2`
   * 信箱：`user.email=lee.mailto@icloud.com` (alntu2 帳戶)
2. **路徑符合 `/Users/yiching/repo05/leemailto2008/`**：
   * 載入配置：`~/.gitconfig-leemailto2008`
   * 信箱：`user.email=lee.mailto2008@gmail.com` (leemailto2008 帳戶)

> [!IMPORTANT]
> **AI 提醒**：若新專案目錄在上述路徑之外（例如在 `repo06` 等其他目錄），`includeIf` 將不會觸發。此時必須**手動設定本地 Git 信箱**（例如 `git config --local user.email "對應信箱"`）來符合遠端帳戶。

---

## 2. SSH 配置檔案 (SSH Profiles)

SSH 設定檔位於 `~/.ssh/config`，定義了以下不同的 GitHub 連線 Host：

| 帳號別名 (Host) | 對應 GitHub 帳號 | 使用之 SSH 金鑰 (IdentityFile) | 說明 |
| :--- | :--- | :--- | :--- |
| **`github.com`** | `alntu2` | `~/.ssh/id_rsa` | 系統預設連線金鑰 |
| **`github-icloud`** | `alntu2` | `~/.ssh/id_rsa_alntu2` | iCloud 帳號專用別名 |
| **`github-gmail`** | **`leemailto2008`** | `~/.ssh/id_ed25519_leemailto2008` | Gmail 帳號專用別名 |

---

## 3. AI 助手操作標準指南 (Standard Operating Procedure for AI)

當 Andrew 要求將代碼推送 (Push) 至 GitHub 時，請遵循以下步驟：

1. **確認目標倉庫的擁有者 (Owner)**：
   * 例如目標為 `leemailto2008/some_repo`，代表擁有者是 `leemailto2008`。
2. **切換 Git 遠端 URL 為對應的 SSH Host**：
   * 預設 URL: `git@github.com:leemailto2008/some_repo.git` (會因為權限 denied 失敗，因為預設走 `alntu2`)
   * **必須修改為**: `git@github-gmail:leemailto2008/some_repo.git`
   * 使用指令：`git remote set-url origin git@github-gmail:leemailto2008/some_repo.git`
3. **確認並設定本地 Git 信箱 (Local Email)**：
   * 檢查當前目錄是否被 `includeIf` 覆蓋。若無，請手動設定：
     `git config --local user.email "lee.mailto2008@gmail.com"`
4. **修正已建立的 Commit 作者（選用）**：
   * 若在設定正確信箱前就已建立 Commit，請執行以下指令重設作者：
     `git commit --amend --reset-author --no-edit`
5. **執行推送**：
   * `git push -u origin main`
