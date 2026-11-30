# 小红书运营工作台

这是面向画室的小红书运营工作台，不依赖 Autoxhs 源码。它覆盖美术知识分享、画室/学员作品分享和兴趣活动策划。账号规范、草稿、审核结果和排期保存在当前文件夹的 `studio.sqlite3`，图片保存在 `media/`。

## 启动

Windows 可运行 `run.ps1`。首次启动时会创建项目自己的 Python 环境并安装依赖。也可以在 PowerShell 手动运行：

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## 发布为可分享网址

这个项目是 Streamlit 应用，部署地址为 `*.streamlit.app`。如果使用已连接的 GitHub 仓库，推送代码后 Streamlit 会自动重新部署。

1. 将本文件夹中的应用源码上传到你自己的 GitHub 仓库。不要上传 `.venv`、`studio.sqlite3`、`media/` 或任何 API Key。
2. 在 Streamlit Community Cloud 选择该仓库和 `app.py` 部署。
3. 在应用的设置中添加 Secrets，内容为 `PUBLIC_APP = true` 和 `APP_PASSWORD = "设置一个仅分享给可信成员的密码"`。没有设置访问密码时，共享部署会锁定页面。
4. 部署完成后复制平台提供的 `*.streamlit.app` 网址给成员，并单独发送访问密码。

配置 `APP_PASSWORD` 后，网页会要求输入访问密码。工作台内的账号设置、草稿和素材属于同一个共享实例，持有访问密码的人都能看到和修改。Streamlit Community Cloud 的 SQLite 数据库仍保存在应用目录，重启或重新部署后草稿和账号设置可能丢失。配置下方的 Supabase Storage 后，作品图片保存在私有云存储中。API Key 仅在各自浏览器会话中使用，不应写进仓库或 Secrets。

## 微信图片自动同步与云端存储

图片同步在 Windows 电脑上运行。它扫描你首次选择的文件夹及其子文件夹，查找 JPG、PNG 和 WebP 图片，等待文件写入完成后上传到私有 Supabase bucket。请直接选择微信设置中实际使用的自动保存目录，避免监视下载、桌面等包含其他图片的宽泛目录。单张图片最大 10 MB，内容相同的图片不会重复保存。微信缓存里的 `.dat` 文件、聊天记录、文字、头像和其他文件不会读取。素材收件箱默认只显示网页上传的图片和用户确认保留的旧作品，旧同步素材可切换显示并批量删除。

1. 在 Supabase 创建项目，在 Dashboard 的 SQL Editor 执行 `supabase-storage-setup.sql`。该脚本创建私有 `studio-assets` bucket，并允许公开 anon key 仅向 `wechat-inbox/` 路径新增图片及 JSON 元数据。素材读取和签名链接使用 service role key。
2. 在 Streamlit Community Cloud 的应用 Secrets 中保留现有设置，并增加以下两项。`SUPABASE_SERVICE_ROLE_KEY` 只能放在 Streamlit Secrets，不能填入同步助手或提交到 GitHub。

   ```toml
   SUPABASE_URL = "https://你的项目编号.supabase.co"
   SUPABASE_SERVICE_ROLE_KEY = "Supabase 项目 service_role key"
   ```

3. 推送新版工作台后，在电脑上配置微信把需要分享的图片保存到一个专用文件夹。
4. 双击运行 `run-wechat-sync.ps1`。首次运行时选择微信实际的自动保存文件夹，并填入 Supabase Project URL 和 anon/public key。同步助手的本机配置保存在 `%APPDATA%\RednoteStudio\wechat_sync.json`。如果只需上传少量图片，可直接在工作台「作品素材」中选择图片，不用运行文件夹同步助手。
5. 新图片上传后会出现在工作台「作品素材」中，并标记为「授权待确认」。补充作品说明并确认作者（未成年人则包括监护人）同意公开展示后，才用于笔记。

Supabase 图片会持久保存。Streamlit Community Cloud 的 SQLite 数据库仍可能在重启或重新部署后丢失，账号设置、草稿和排期目前没有迁移到 Supabase。

首次打开后，在左侧填写 OpenAI API Key，再到「账号规范」保存账号定位、目标读者和内容规则。API Key 只留在当前运行会话，不会写入数据库。

「生成内容」可以按主题写一篇，也可以根据本周重点批量生成计划篇数的草稿。草稿需要逐篇审核，通过后可加入发布计划。排期是本机日历记录，发布时打开小红书创作中心，检查内容后手动发布。

## 当前功能边界

- 支持账号规范、主题生成、AI 文本审核、修改、草稿保存、排期记录和 Markdown 导出。
- 美术知识草稿可记录来源链接和依据，活动草稿包含日期、时间、对象、地点、费用、名额及报名方式。
- 作品素材收件箱可使用 Supabase 私有存储，也可在未配置时回退到本机目录，并记录作品背景及展示授权确认。素材可单张或批量永久删除，操作前需要确认。隐藏素材只从列表收起，可恢复显示。
- 活动草稿可单独请求 DALL·E 生成插画，再由工作台把活动标题与信息排成 PNG 海报；图片生成会消耗 OpenAI API 额度。
- 没有读取微信群或微信缓存的连接器。同步助手只监视你明确选择的图片文件夹。
- 小红书扫码登录与发布使用 `xhs` 社区客户端接口，平台改版后可能失效。扫码会话只保存在当前工作台运行会话中。
- AI 审核是辅助检查，不核实外部事实或图像，也不保证平台审核结果。
- 小红书登录和无人值守发布不包含在此工作台中。发布走官方创作中心的人工确认流程。
