# MCP 入门与能力解耦

你对 AI 说：“帮我查一下订单 A123 到哪了。”模型能理解这句话，订单状态却保存在订单系统中。AI 应用需要连接查询工具，拿到真实结果，再交给模型回答。

**MCP（Model Context Protocol，模型上下文协议）规定 AI 应用怎样连接这些外部工具和数据。** 先从“查订单”讲起，再用一个能在桌面显示爱心的小工具，把调用过程实际跑通。[官方入门](https://modelcontextprotocol.io/docs/getting-started/intro)

## 目录

- [我的核心判断](#我的核心判断)
- [三种核心能力](#三种核心能力)
- [Host Client 和 Server 的分工](#host-client-和-server-的分工)
- [一次工具调用的完整过程](#一次工具调用的完整过程)
- [用 SDK 写一个最小 MCP 服务](#用-sdk-写一个最小-mcp-服务)
- [实践 让 Codex 显示桌面爱心](#实践-让-codex-显示桌面爱心)
- [配置中的命令与 URL](#配置中的命令与-url)
- [MCP API 和 Function Calling 的关系](#mcp-api-和-function-calling-的关系)
- [MCP 与 RAG 的结合](#mcp-与-rag-的结合)
- [接入时还要理解的要点](#接入时还要理解的要点)

## 我的核心判断

> [!IMPORTANT]
> **MCP 可以理解为：把解耦后的能力，以统一协议提供给 AI 应用使用。**
>
> 这些能力包括 **Tools（可执行操作）、Resources（可读取的数据与上下文）、Prompts（可复用的提示词模板）**。

把这个理解展开，就是三个层次：

- **业务实现**负责具体工作，例如查订单、搜索文档、读取文件。
- **MCP Server**把这些能力组织成可发现、可使用的接口。
- **AI 应用**通过 MCP 接入能力，并结合用户需求与模型判断使用它们。

**MCP 是连接规则，MCP Server 是承载能力的程序。** 业务实现与 AI 应用通过协议接口衔接；服务端内部仍可以调用已有函数、数据库或 API。

下面是“能力解耦”的一种设计方式：

```mermaid
flowchart LR
    A[AI 应用 A] <-->|MCP| S[MCP Server]
    B[AI 应用 B] <-->|MCP| S
    S --> F[业务函数]
    S --> D[数据库]
    S --> P[已有 API]
```

同一个 Server 可以供多个兼容应用接入，应用也可以连接多个 Server。实际接入取决于双方支持的能力、传输方式与权限配置。[官方架构](https://modelcontextprotocol.io/docs/learn/architecture)

## 三种核心能力

| 类型 | 提供什么 | 示例 | 常见使用方式 |
|---|---|---|---|
| **Tools** | 可执行的操作 | 查询订单、搜索知识库、修改文件 | 模型根据任务提出调用请求，应用执行 |
| **Resources** | 可读取的数据与上下文 | 文档内容、数据库表结构 | 应用选择、读取并组织上下文 |
| **Prompts** | 可复用的提示词模板 | 客服回复模板、代码审查模板 | 用户通过应用选择模板并填写参数 |

一个 Server 可以只提供其中一类。模型、应用、用户的分工是常见交互设计，具体界面可以有不同实现。[服务端能力说明](https://modelcontextprotocol.io/docs/learn/server-concepts)

以订单业务为例：

- **Tool**：执行 `query_order("A123")`，查询订单状态。
- **Resource**：读取订单表字段说明，了解 `status` 字段含义。
- **Prompt**：选择“解释订单状态”模板，把查询结果组织成客户能理解的回复。

Resources 通常通过 URI 标识；应用可以读取并选取相关内容，而不是每次把所有数据送给模型。[Resources 说明](https://modelcontextprotocol.io/specification/2025-11-25/server/resources)

Prompts 可以带参数，客户端获取模板后再交给模型使用。例如“代码审查”模板可以接收待审查代码和关注点。[Prompts 说明](https://modelcontextprotocol.io/specification/2025-11-25/server/prompts)

## Host Client 和 Server 的分工

| 角色 | 含义 | 查询订单时的职责 |
|---|---|---|
| **Host** | 用户使用的 AI 应用 | 管理对话、模型和工具使用 |
| **Client** | Host 内部负责 MCP 通信的组件 | 与订单 Server 交换请求和结果 |
| **Server** | 对外提供能力的程序 | 接收查询请求，调用订单业务代码 |

Server 可以运行在本机，也可以部署在远程。Host 通常为不同 Server 创建相应的 Client；日常说某款软件是“MCP 客户端”，往往是在泛指整个宿主应用。[官方架构](https://modelcontextprotocol.io/docs/learn/architecture)

## 一次工具调用的完整过程

假设订单 Server 提供一个查询函数：

```text
query_order(order_id: str)
```

下面是接入后的业务调用示例（按先后顺序从上到下）：

```mermaid
sequenceDiagram
    participant U as 用户
    participant A as AI 应用
    participant M as 大模型
    participant S as 订单 MCP 服务
    participant D as 订单数据库

    A->>S: 获取工具清单 tools/list
    S-->>A: 返回工具名称、描述和参数格式
    U->>A: 查一下订单 A123 为什么没发货
    A->>M: 提供用户问题和可用工具
    M-->>A: 请求调用 query_order，参数为 A123
    A->>S: 通过 Client 发送 tools/call
    S->>D: 执行订单查询
    D-->>S: 返回订单状态和原因
    S-->>A: 返回查询结果
    A->>M: 提供工具结果
    M-->>A: 根据结果组织回答
    A-->>U: 订单正在等待仓库出库
```

**模型提出调用意图，应用负责执行调用，Server 完成实际业务操作。** 工具定义中的名称、描述和参数结构，让应用与模型知道它能做什么、需要什么输入。[Tools 说明](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)

## 用 SDK 写一个最小 MCP 服务

**SDK（Software Development Kit，软件开发工具包）就是别人提前写好、供开发者使用的一套现成代码。** 这里使用的 SDK 是 Python 的 `mcp` 包，它负责接收 MCP 请求、找到对应工具、把执行结果传回应用。

下面使用 `mcp==1.27.0` 的 `FastMCP` 接口，创建一个文字测试工具：[对应版本的官方示例](https://github.com/modelcontextprotocol/python-sdk/tree/v1.27.0#quickstart)

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("screen-heart")


@mcp.tool()
def show_heart() -> str:
    """测试爱心工具的调用。"""
    return "爱心工具已接通"


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

按代码出现的顺序看：

| 代码 | 做了什么 |
|---|---|
| `from ... import FastMCP` | 从现成工具包中取出创建服务的工具 |
| `FastMCP("screen-heart")` | 创建名为 `screen-heart` 的 MCP 服务，保存在变量 `mcp` 中 |
| `@mcp.tool()` | 把下面的函数登记成 MCP 工具 |
| `show_heart` | 函数名，同时成为工具名称；说明文字用于介绍工具用途 |
| `return ...` | 把执行结果返回调用方 |
| `mcp.run(transport="stdio")` | 启动服务，通过标准输入输出接收请求、传回结果 |

最后两行表示“直接运行这个文件时启动服务”。其中 `stdio` 可以理解为两条传话管道：应用把请求送进来，服务把结果传出去。

应用先通过 `tools/list` 获取工具清单，再通过 `tools/call` 请求执行 `show_heart`。SDK 处理这些通信，我们编写的函数负责具体工作。

**这个文字测试版被调用时，只返回“爱心工具已接通”。要显示爱心，需要把动画接进函数，完整示例见下一节。**

## 实践 让 Codex 显示桌面爱心

我希望对 Codex 说一句话，屏幕中央就出现一个红色爱心：停留约 1 秒，再用约 2 秒淡出。我在 Windows 本机配置服务后，通过 Codex 调用工具，亲眼看到了这个效果。

```text
我说：“请调用 show_heart。”
        ↓
Codex 通过 MCP 调用 show_heart，参数为 {}
        ↓
Python 服务启动爱心动画
        ↓
工具返回“已启动爱心动画。”，桌面显示爱心并逐渐淡出
```

**爱心动画是具体功能，MCP 让这个功能能被 Codex 发现和调用。** 这里的 Server 直接启动本地程序，也展示了业务能力可以怎样独立实现。

### 准备示例与依赖

完整源码：[examples/screen-heart/server.py](examples/screen-heart/server.py)。代码分成两部分：

- `animate_heart()`：显示透明、无边框的窗口，绘制红色爱心并逐渐淡出。
- `show_heart()`：登记为 MCP 工具，启动动画进程并返回状态。动画单独运行，MCP 服务继续等待请求。

本例适用于 **Windows 桌面环境**，使用 **Python 3.13、带 Tcl/Tk 的 Tkinter，以及 `mcp==1.27.0`**。Tkinter 用来显示窗口，Python 官方安装包提供 Tcl/Tk 支持。[Tkinter 文档](https://docs.python.org/3.13/library/tkinter.html)

在仓库根目录打开 PowerShell，创建独立环境并安装依赖：

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r examples/screen-heart/requirements.txt
```

### 把服务配置给 Codex

Codex 使用 `config.toml` 配置 MCP 服务。打开用户目录下的 `.codex/config.toml`，保留原有内容，追加服务配置。[Codex MCP 配置说明](https://learn.chatgpt.com/docs/extend/mcp?surface=app)

假设仓库保存在 `D:\MCP-Notes`，配置如下；两处路径都按实际存放位置替换：

```toml
[mcp_servers.screen-heart]
command = 'D:\MCP-Notes\.venv\Scripts\python.exe'
args = ['D:\MCP-Notes\examples\screen-heart\server.py']
env = { PYTHONUTF8 = "1" }
```

- `command`：上一步创建的环境中的 Python 解释器。
- `args`：传给 Python 的参数，这里是完整动画版 `server.py` 的绝对路径。
- `env`：让 Python 使用 UTF-8 处理中文与爱心字符。

配置保存后，重新加载 MCP 服务。若界面提供 Restart／重启入口，可使用该入口；否则退出并重新打开 Codex，让新配置生效。

### 发出调用并观察结果

回到 Codex，输入：

> 请调用 screen-heart 的 show_heart 工具。

预期能观察到两件事：

1. 工具返回 **“已启动爱心动画。”**，表示动画进程已创建。
2. 屏幕中央出现红色爱心，停留片刻后逐渐消失。

如果仍返回“爱心工具已接通”，检查配置是否指向了文字测试版，以及服务是否已经重新加载。修改函数代码后，也要重新加载运行中的服务，才能执行新版代码。

对照整个例子，我最初的“能力解耦”判断就落到了具体操作上：**动画函数实现显示效果，MCP 工具暴露调用入口，Codex 根据用户要求调用它。**

## 配置中的命令与 URL

### 用命令启动本地服务

常见配置形式如下，具体字段以所用应用为准：

```json
{
  "mcpServers": {
    "example": {
      "command": "npx",
      "args": ["-y", "<npm包名>"]
    }
  }
}
```

它告诉应用执行：

```bash
npx -y <npm包名>
```

| 字段或参数 | 含义 |
|---|---|
| `example` | 这项服务的配置名称 |
| `command` | 要运行的可执行程序 |
| `args` | 依次传给程序的参数 |
| `-y` | 自动同意 npx 在需要安装包时的确认提示 |
| `<npm包名>` | 占位符，使用时替换成真实包名并去掉尖括号 |

`npx` 可以执行本地已有或按需获取的 npm 包命令；它本身是通用的包执行工具。[npm npx 文档](https://docs.npmjs.com/cli/v11/commands/npx/)

同类配置也可能使用 `uvx`：

```json
{
  "mcpServers": {
    "fetch": {
      "command": "uvx",
      "args": ["mcp-server-fetch"]
    }
  }
}
```

对应命令是 `uvx mcp-server-fetch`。`uvx` 相当于 `uv tool run`，用于在隔离环境中运行 Python 工具。[uv 工具文档](https://docs.astral.sh/uv/guides/tools/)

| 启动工具 | 主要生态 | 在这里的作用 |
|---|---|---|
| `npx` | Node.js / npm | 运行 npm 包提供的 MCP 服务端命令 |
| `uvx` | Python / uv | 运行 Python 包提供的 MCP 服务端命令 |

**启动 Server 和调用 Tool 是两个动作。** 启动后，应用才能发现并调用它提供的工具；一个 Server 可以提供多个工具。

### 用 URL 连接服务

另一种常见形式是：

```json
{
  "mcpServers": {
    "example": {
      "url": "https://example.com/mcp"
    }
  }
}
```

这里的 URL 是示意地址，表达的是连接一个已经运行的 MCP 服务。具体应用还可能要求填写传输类型、请求头或完成登录授权。

| 传输方式 | 怎样通信 | 常见场景 |
|---|---|---|
| **stdio** | Client 启动子进程，通过标准输入输出交换消息 | 本机运行的工具 |
| **Streamable HTTP** | Client 通过 HTTP 与服务交换消息，可使用 SSE 流式返回 | 在线服务或共享部署的服务 |

在上述配置场景中，命令启动常搭配 stdio，URL 连接常搭配 HTTP。HTTP 服务也可以运行在本机。[传输规范](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

## MCP API 和 Function Calling 的关系

> [!IMPORTANT]
> **我对调用流程的判断：**
>
> **大模型生成工具调用请求 → AI 应用通过 MCP 协议发送请求 → MCP Server 调用业务 API → 结果返回，模型生成回答。**
>
> 我把这个订单查询过程简记为：“大模型发送 Function Calling，AI 应用调用 MCP，MCP 调用 API。”其中，“MCP 调用 API”的实际执行者是 MCP Server 中的代码。

先区分两个角色：**大模型负责理解问题、生成调用请求和回答；AI 应用是使用模型、连接工具、执行请求的程序。** 下面看一次订单查询怎样完成。

### 第一步 订单系统提供业务 API

假设电商公司的后端提供一个接口：

```http
GET /orders/A123
```

程序请求这个接口，就能得到：

```json
{
  "order_id": "A123",
  "status": "已发货"
}
```

这里的 **业务 API**，就是订单系统留给其他程序的查询入口。手机 App、网页、客服系统都可以使用它。

### 第二步 MCP Server 把查询能力提供给 AI 应用

开发者编写一个 MCP Server，把订单查询包装成工具，并描述清楚：

```text
工具名称：query_order
用途：根据订单号查询订单状态
参数：order_id，字符串，必填
```

AI 应用通过 MCP 获取工具清单，知道这个服务能查订单、需要传入订单号。应用再把这些工具说明提供给模型。[工具发现与调用](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)

### 第三步 模型通过 Function Calling 表达调用意图

这时，你输入：

> 帮我查一下订单 A123 到哪了。

模型结合工具说明，生成一个工具调用请求。用简化格式表示：

```json
{
  "name": "query_order",
  "arguments": {
    "order_id": "A123"
  }
}
```

它相当于对 AI 应用说：

> 请执行 `query_order`，订单号是 A123。

**Function Calling 让模型把“要用哪个工具、传什么参数”表达成程序能处理的格式。** 接下来，应用根据这个请求执行调用。

### 第四步 应用通过 MCP 发送请求 Server 完成查询

AI 应用通过 MCP，向 Server 发送工具调用请求。Server 中的代码收到请求后，访问订单 API：

```http
GET /orders/A123
```

订单系统返回“已发货”，Server 把结果传回 AI 应用。应用把结果交给模型，模型再回答：

> 你的订单 A123 已发货。

在这个例子里，三个概念分别落在三个具体动作上：

- **Function Calling**：模型说“调用 `query_order`，参数是 A123”。
- **MCP**：规定 AI 应用与 Server 怎样发现工具、发送请求和返回结果。
- **业务 API**：订单系统提供查询入口，Server 中的代码请求这个入口。

所以，“MCP 调用 API”的实际执行者是 **MCP Server 中的代码**。Server 也可以直接运行 Python 函数、读取文件或查询数据库，具体取决于工具怎样实现。

这也对应前面的“能力解耦”：订单查询能力独立实现，Server 通过 MCP 把它提供给 AI 应用，模型根据用户需求提出调用。

## MCP 与 RAG 的结合

假设已有一个知识库检索函数：

```text
search_knowledge_base(query: str)
```

它内部执行 BM25、向量检索和重排。把这个函数包装成 MCP Tool 后，支持 MCP 的应用就可以调用知识库搜索能力。

```mermaid
flowchart TD
    A[AI 应用] -->|MCP 工具调用| B[知识库搜索工具]
    B --> C[BM25 召回]
    B --> D[向量召回]
    C --> E[融合与重排]
    D --> E
    E --> F[返回相关片段和来源]
    F --> A
    A --> G[交给模型生成回答]
```

在这个设计里，**RAG 负责检索与基于资料的回答流程，MCP 负责把检索能力提供给外部应用。** 检索算法、排序参数和引用方式仍由业务代码决定。

## 接入时还要理解的要点

### 工具描述与参数结构

工具描述会影响模型对用途的判断。例如 `query_order` 可以描述为“按订单号查询状态、物流与未发货原因”，参数结构则明确 `order_id` 是必填字符串。服务端仍要校验参数，并返回能区分“查无订单”和“查询失败”的结果。[Tools 说明](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)

### 身份与权限

订单查询需要验证当前用户有权查看该订单；退款等写操作还需要相应的业务授权。本地服务应限制文件和系统访问范围，远程服务应验证访问者身份。令牌、密码等凭据通过本地配置或密钥管理提供，公开示例使用占位符。[安全实践](https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices)

### 传输方式与协议版本

连接前核对客户端与服务端支持的传输方式和协议版本。旧教程常见的 HTTP+SSE 已由 Streamable HTTP 接替；stdio 仍适用于本地进程通信。[传输规范](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

### 配置格式与应用支持范围

`mcpServers`、`command`、`args`、`url` 是常见应用配置形式。选择服务时，要同时核对所用应用的配置文档，以及它对 Tools、Resources、Prompts 的支持范围。