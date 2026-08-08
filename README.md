# 大模型辅助人物资料库系统

## 部署结构

- 前端：`Vue 3 + Vite`，部署到 `Vercel`
- 后端：`FastAPI`，部署到独立平台，例如 `Railway`、`Render`、云服务器
- 数据库：开发环境可用 `SQLite`，生产环境建议使用 `PostgreSQL`

## 本地开发

### 1. 设置后端环境变量

```powershell
$env:DEEPSEEK_API_KEY = "你的密钥"
```

如果你已经有兼容的自定义模型服务，也可以设置：

```powershell
$env:AI_MODEL = "deepseek-chat"
```

### 2. 一键启动本地生产模式

```powershell
.\start.ps1
```

访问 http://localhost:8000

### 3. 开发模式（热重载）

```powershell
.\dev.ps1
```

前端：http://localhost:5173 | 后端：http://localhost:8000

---

## 系统模块

| 模块 | 路径 | 功能 |
|------|------|------|
| 模块一 | `/extract` | 粘贴原始文本 → AI提取字段 → 人工确认入库 |
| 模块二 | `/search` | 多维度筛选、排序、导出CSV/Excel、多人对比 |
| 模块三 | `/opinions/:id` | AI生成观点草稿 → 人工填写来源URL → 复核 |
| 模块四 | `/report/:id` | 关系网络图、标签画像、一键导出Word报告 |

## 技术栈

- **前端**：Vue 3 + TypeScript + Element Plus + Vite
- **后端**：FastAPI + SQLite + SQLAlchemy
- **AI**：DeepSeek/OpenAI 兼容接口

## 前端部署到 Vercel

### 1. 导入项目

- 在 Vercel 中导入当前仓库
- 将 `Root Directory` 设置为 `frontend`
- `Build Command` 使用 `npm run build`
- `Output Directory` 使用 `dist`

### 2. 配置前端环境变量

- 参考 [frontend/.env.example](file:///d:/desktop/模拟人物系统/frontend/.env.example)
- 在 Vercel 项目中配置：

```env
VITE_API_BASE_URL=https://your-backend-domain.example.com/api
```

### 3. SPA 路由处理

- `frontend/vercel.json` 已包含前端路由回退配置
- 部署后可直接访问 `/extract`、`/search`、`/report-center` 等前端路由

## 前端部署到 Netlify

### 1. 导入项目

- 在 Netlify 中导入当前仓库
- 保持仓库根目录为默认值 `/`
- 仓库根目录的 [netlify.toml](file:///d:/desktop/模拟人物系统/netlify.toml) 已声明构建命令和发布目录

### 2. 配置前端环境变量

- 参考 [frontend/.env.example](file:///d:/desktop/模拟人物系统/frontend/.env.example)
- 在 Netlify 站点环境变量中配置：

```env
VITE_API_BASE_URL=https://your-backend-domain.example.com/api
```

### 3. SPA 路由处理

- [netlify.toml](file:///d:/desktop/模拟人物系统/netlify.toml) 已包含单页应用回退规则
- 部署后可直接访问 `/extract`、`/search`、`/report-center` 等前端路由

## 后端独立部署

### 1. 安装依赖

```bash
pip install -r backend/requirements.txt
```

### 2. 配置后端环境变量

- 参考 [backend/.env.example](file:///d:/desktop/模拟人物系统/backend/.env.example)
- 至少需要配置：

```env
DATABASE_URL=postgresql+psycopg://user:password@host:5432/dbname
CORS_ORIGINS=https://your-frontend-project.vercel.app
DEEPSEEK_API_KEY=your_api_key
AI_MODEL=deepseek-chat
```

说明：

- `DATABASE_URL` 不设置时，默认回退到本地 `SQLite`
- 生产环境建议不要继续使用 `SQLite`
- `CORS_ORIGINS` 支持多个域名，使用英文逗号分隔
- 如果前端部署在 Netlify，请把 `CORS_ORIGINS` 设置为你的 `https://xxx.netlify.app`

### 3. 启动后端

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

如果你的部署平台支持启动命令，可直接使用：

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

### 4. 健康检查

- 后端已提供健康检查接口：`/api/health`
- 示例：[https://your-backend-domain.example.com/api/health](https://your-backend-domain.example.com/api/health)

## 上线检查清单

- 前端 Vercel 项目根目录设置为 `frontend`
- 或者前端 Netlify 直接从仓库根目录导入
- 前端已配置 `VITE_API_BASE_URL`
- 后端已配置 `CORS_ORIGINS`
- 后端已配置 `DEEPSEEK_API_KEY`
- 后端已切换到生产数据库
- 前端可正常请求 `/api/health`

## Render 一体化部署（推荐用于在线预览）

仓库根目录的 `render.yaml` 会创建一个 Docker Web Service 和一个 PostgreSQL 数据库。
前端与后端使用同一个域名，因此前端不需要额外设置 `VITE_API_BASE_URL`。

1. 将当前代码推送到 GitHub。
2. 在 Render 创建 Blueprint，并选择此仓库。
3. 按提示填写 `DEEPSEEK_API_KEY`，然后开始部署。
4. 首次打开站点后立即注册管理员账号；第一个账号创建后，线上注册会自动关闭。

默认 Blueprint 使用 Render 免费实例，不会主动选择付费套餐。免费 Web Service 闲置后会休眠，
免费 PostgreSQL 数据库会在 30 天后到期；正式长期使用前请升级数据库并配置备份。
