# 三条对话不变量

计划。不改产品行为。执行从你明确说开始才算。

原型是可丢弃的，路径 `/tmp/owui-invariant-fork/fork.py`。它按现有查询规则跑了两组分叉，没有启动界面。

## 现状（从代码读到的）

文件夹的工作目录已经在用。`folder.data.machine_id` 和 `folder.data.working_directory` 留着。`POST /api/v1/chats/new` 在机器匹配时把目录写入 `chat.working_directory`（`backend/open_webui/routers/chats.py` 948–951）。新对话补全只在没有 `chat_id` 时从文件夹取目录（`backend/open_webui/main.py` 1103–1115）。终端和文件浏览读同一字段（`Chat.svelte` 的 `machine_cwd`，`FolderModal.svelte`，`FileNav.svelte`）。

`chat` 没有 `parent_id` 列。一条对话用 `folder_id` 挂在文件夹上。侧边栏在 `RecursiveFolder.svelte` 里按文件夹递归，文件夹展开后的对话是平铺的 `ChatItem`。

子代理用 `meta.internal = true` 和 `meta.parent_chat_id`。`get_children_by_parent_id` 只返回 internal 行（`chats.py` 783–794）。跑完后 `process_pending_internal_messages` 把结果写回父对话。这条路径留着。

临时聊天的 id 以 `temporary:` 开头（`src/lib/utils/chatId.ts`）。`saveChatHandler` 在 `$temporaryChat` 为真时不调用 `updateChatById`（`Chat.svelte` 6111–6122）。这条路径留着。

## 原型里实际发生的事

子对话如果复用 `parent_chat_id` 且 `internal` 为真，子代理查询把用户子对话和子代理一起返回：`['sub', 'child-reuse']`。侧边栏平铺列表不把它画在父对话那一行下面。

子对话如果放进另一个文件夹，它的 `folder_id` 不是父对话所在的文件夹，父对话那一行下面仍然没有它。

子对话如果用另一把键 `sidebar_parent_id` 且不标 internal，子代理查询只返回 `['sub']`。现有侧边栏列表仍然是平的：`['parent', 'child-own']`。要出现在父对话下面，列表组件必须按这把键再嵌一层。

旁路正文如果放进父对话 history 再保存，父行包含这段正文。旁路如果走临时聊天、父对话保存被跳过，父行不包含这段正文。

## 推荐

子对话用 chat 上的另一把父子键，不用文件夹，也不复用 `parent_chat_id`。旁路用挂在当前会话上的临时聊天，不把旁路写成父历史里的一条消息。

## 依赖

三条都从主干拉出，彼此不阻塞。

| id | 从哪拉 | 等待 | 可以改的文件 |
|---|---|---|---|
| pr-cwd | 主干 | 无 | 不改文件，除非现场检查失败。失败时只动 `routers/chats.py`、`main.py`、`Chat.svelte` 里已经在抄目录的那几处 |
| pr-child | 主干 | 无 | `models/chats.py`、`routers/chats.py`、`RecursiveFolder.svelte`、`ChatItem.svelte` |
| pr-aside | 主干 | 无 | `Chat.svelte`、`src/lib/utils/chatId.ts` |

建议落地顺序是 pr-cwd，然后 pr-child，然后 pr-aside。后两条都改对话界面，先合并 pr-child 再改 pr-aside，避免 `Chat.svelte` 两边同时动。它们在文件上仍然可以各开分支。

要你看过界面再合并的是 pr-cwd、pr-child 和 pr-aside。pr-cwd 要新增本机目录，这是交互。

## 已定

- 工作目录包含两类路径。已连接机器上的路径留着。另外要能选你打开浏览器的这台电脑上的目录。
- 子对话留在侧边栏里。你可以手动收起，做完后不自动消失。
- 旁路回到主线后留下一份可以再打开的侧边记录。记录不在主对话历史里。
- 旁路默认读当前主对话的上下文，并且有开关。关掉之后，旁路不带主对话上下文。

## pr-cwd

一组对话的新对话和终端从文件夹的 `working_directory` 开始。

- ✅ 依赖：无
- ✅ 改动：已连接机器上的目录保持现在的拷贝。另加一条本机目录的绑定。失败时只动 `routers/chats.py`、`main.py`、`Chat.svelte` 里已经在抄目录的那几处，加上选本机目录的入口。提交 `55a4082e4`
- ✅ 你看到的结果：文件夹绑的是已连接机器路径或本机路径时，新建对话和终端都从这条路径开始。本机目录已写入文件夹。本机文件夹里新开的终端进程 87437 的当前目录是 `/private/tmp/owui-cwd-local`。已连接机器文件夹目前显示不可用，那边的终端没有打开。新建对话的目录已经写上

现场检查：

- ✅ 打开绑了已连接机器目录的文件夹，新建对话。通过条件：这条对话的 `chat.working_directory` 等于该文件夹的 `data.working_directory`。对话 `7d6e0c63-cc1b-42f4-abeb-95e1a861ac86` 是 `/tmp/owui-cwd-machine`，与文件夹 `b53b1055-c00b-464d-9fca-24d653377423` 相同
- ✅ 打开绑了本机目录的文件夹，新建对话并打开终端。通过条件：两者都从这条本机路径开始。对话 `d99e800e-2550-42c0-977e-ec64eaf625d9` 是 `/private/tmp/owui-cwd-local`。同一文件夹里新开的终端当前目录也是这条路径
- ✅ 在同一文件夹打开终端。通过条件：终端当前目录等于该文件夹的 `data.working_directory`
- ✅ 库检查：文件夹 `e175e251-389a-44a9-8950-2f167705ee6e` 的 `data.working_directory` 是 `/private/tmp/owui-cwd-local`

性能：

- ✅ 指标：`POST /api/v1/chats/new` 的耗时
- ✅ 探针：对同一文件夹连续创建 20 条对话，先在主干上记中位数。主干 `ac410d0df` 与当前 `85abce71a` 各 5 轮，每轮 20 次，轮流进行。每轮中位数再取中位数。主干 5.28ms，范围 5.19–5.88ms。当前 5.29ms，范围 5.10–5.66ms。差 0.02ms。0 次失败。每次都返回了新对话 id。主机负载当时约 6–9，10 核
- ✅ 失败线：中位数比主干高过 50ms。先在主干上量，再量带本机目录的创建。没有越过。当时没有单独做剖析。轮中位数的波动不到 1ms，50ms 这条线不落在波动里

## pr-child

父对话下面能展开一条有自己历史的子对话。

- ✅ 依赖：无。建议在 pr-cwd 的现场检查通过之后再做
- ✅ 文件：`backend/open_webui/models/chats.py`、`backend/open_webui/routers/chats.py`、`src/lib/components/layout/Sidebar/RecursiveFolder.svelte`、`src/lib/components/layout/Sidebar/ChatItem.svelte`。提交 `932cbab61`
- ✅ 改动：给用户可见的子对话加 `meta.sidebar_parent_id`。列表按这把键嵌在父 `ChatItem` 下。不设置 `meta.internal`，不写 `meta.parent_chat_id`。子行默认展开，手动收起后刷新仍然收起，不会因为对话结束而从列表消失
- ✅ 你看到的结果：侧边栏里父对话可展开，下面是子对话。点进去是另一份历史

现场检查：

- ✅ 在一条已保存对话上新建子对话，发送一句只有子对话里有的话。通过条件：侧边栏父行展开后能看到子行，点开后能看到那句话。父对话 `70ea1fa3-60f9-4b36-9dcd-f7fdd4e584f1`，子对话 `278c050d-ecc3-4659-b74a-10883b9e0916`，句子 `purple-finch-only-child` 只在子对话里
- ✅ 库检查：子行 `meta.sidebar_parent_id` 等于父 id。`get_children_by_parent_id` 的条件（`internal` 且 `parent_chat_id`）查不到这行。父对话的 history 里没有那句话。子对话 `278c050d-ecc3-4659-b74a-10883b9e0916` 的 `sidebar_parent_id` 是 `70ea1fa3-60f9-4b36-9dcd-f7fdd4e584f1`，`internal` 和 `parent_chat_id` 都空。按那两个条件查询结果为空。父对话的 chat JSON 和消息表里都没有 `purple-finch-only-child`

性能：

- ✅ 指标：文件夹对话列表响应的体积
- ✅ 探针：先在主干对 `GET` 文件夹对话列表记响应字节数。落地后对一个有 20 条子对话的父行再记一次。接口每页 10 条父对话，子对话附在父对话所在的那一页。主干第 1 页 5 次都是 2186 字节。当前含这 20 条子对话的那一页 5 次都是 8147 字节。两边都是 200。字段里没有 `history`、`messages` 或消息正文。`snippet` 为空
- ✅ 失败线：响应里出现子对话的 `history` 或消息正文。列表只带 id、标题和父 id。没有出现 history 或正文。当前这一页还带有 `sidebar_parent_id`、时间、`snippet`、归档和活动状态

## pr-aside

当前对话里临时问一句，回到主线后，这句原文不在主对话历史里。

- ✅ 依赖：无。建议在 pr-child 合并之后再改 `Chat.svelte`
- ✅ 文件：`src/lib/components/chat/Chat.svelte`、`src/lib/utils/chatId.ts`。提交 `85abce71a`
- ✅ 改动：旁路正文不进入父对话 history。另存一份可以再打开的侧边记录，并带一个默认开启的“读取主对话上下文”开关。父对话的 `updateChatById` 请求体不含旁路原文
- ✅ 你看到的结果：从一条已保存对话发出旁路，再回到原对话，原对话消息条数与发送前相同。侧边记录仍能打开，里面有旁路原文。默认这次请求带有主对话上下文。关掉开关后再发一次，请求不带主对话上下文

现场检查：

- ✅ 打开一条已保存对话，记下消息条数，发送一句旁路原文，再回到这条对话。通过条件：消息条数不变，界面上看不到旁路原文。父对话 `70ea1fa3-60f9-4b36-9dcd-f7fdd4e584f1` 的消息表在旁路前后都是 2 条
- ✅ 库检查：父对话的 history 和它的消息表里都没有旁路原文。侧边记录 `937004a2-3699-42de-a4bc-3aa1bb195ccd` 有原文，`aside_parent_id` 指回父对话，页面上能按父对话再打开

性能：

- ✅ 指标：回到主对话时的保存请求数。对话 `a7bd1c71-c652-4911-9aff-1943ab526097` 上发旁路 `SC-A-1` 再点返回，针对父对话 id 的 `POST /api/v1/chats/{id}` 是 0。旁路期间只有 `POST /api/v1/chats/new`。侧边记录 `3b1cd4dc-d1fb-4558-aaff-176269a0f910` 有这句，父对话消息表是 0。这是 1 次，不是 5 次
- ✅ 探针：对话 `a7bd1c71-c652-4911-9aff-1943ab526097` 上交替 5 轮。普通消息 `SC-ALT-N-1` 到 `SC-ALT-N-5` 的助手行都是 `done=1`、内容 `ok`。针对父 id 的 `POST /api/v1/chats/{父id}` 每轮都是 0。旁路 `SC-ALT-A-1` 到 `SC-ALT-A-5` 都写到旁路记录 `3b1cd4dc-d1fb-4558-aaff-176269a0f910`，并带一次临时聊天的 `runs/cancel`。父 id 写请求每轮都是 0，请求体里没有旁路原文。返回后发送框没有停在「停止」。旁路记录上这 5 条都只有用户行，没有助手行，运行已取消。父对话消息表和 chat JSON 里 `SC-ALT-A` 是 0 条。普通消息和旁路的父 id 写请求中位数都是 0，范围都是 0。主机负载从约 8 到约 12–14，10 核。`SC-ALT-N-1` 用资源计时，该窗口里没有父 id 这条 URL。其余轮用页面里的 `fetch` 计数
- ✅ 失败线：旁路期间出现针对父对话 id 的 `updateChatById`，或请求体含旁路原文。旁路期间没有这类请求。关掉上下文开关后的补全请求不含主对话里的 `owui-cwd-local`，打开时含有

## 没证明的

三条里，新建对话耗时和文件夹列表体积已经量过。回到主对话时的保存请求数在交替 5 轮里中位数是 0，范围是 0。`POST /api/v1/chats/new` 的中位数差是 0.02ms，没有越过 50ms。文件夹列表没有带出子对话 history 或正文。

pr-cwd 的已连接机器文件夹原先连不上，因为 `data.machine_id` 是 `bench-machine`，而 `machines.connections` 里没有它。当时唯一在线的连接是 `m_b13b8cc1`，名字 This computer，`url` 是 `local://m_b13b8cc1`。文件夹已改绑到这台机器。保存时本机目录被收成 shell 的物理路径，`data.working_directory` 从 `/tmp/owui-cwd-machine` 变成 `/private/tmp/owui-cwd-machine`。侧边栏现在显示 This computer。在该文件夹里新开的终端进程 77021 的当前目录是 `/private/tmp/owui-cwd-machine`，与文件夹的 `data.working_directory` 相同。旧对话 `02c59e99-6bfd-4c33-b0c8-49103a279c48` 的 `chat.machine_id` 仍是 `bench-machine`，打开它时机器按钮仍是「不可用的机器」。这次核对没有为了让终端通过而改产品代码。随后本机机器的文件浏览改为 filesystem，选择目录的对话框可以离开启动目录 `backend`。远程机器仍用各自的主目录。新建对话的 `working_directory` 已经等于文件夹路径。保存请求数的交替 5 轮已经做完。普通消息 `SC-ALT-N-1` 到 `SC-ALT-N-5` 的助手行都是 `done=1`、内容 `ok`。旁路 `SC-ALT-A-1` 到 `SC-ALT-A-5` 的原文只在旁路记录里，父对话消息表是 0 条。返回后发送框没有停在「停止」。

侧边记录是一条普通对话，聊天 JSON 里有 `aside_parent_id`。

`persistAside` 在已有 `recordId` 时调用 `updateChatById`，写入的 `history` 是这次旁路会话的 `asideHistory`。`beginAside` 把会话历史重置成 `{ messages: {}, currentId: null }`，所以这次写入的历史里只有新的一轮。`messages` 是 `createMessagesList(asideHistory, asideHistory.currentId)`，也只含这一轮。`update_chat_by_id` 用 `merge_history` 合并消息表，`currentId` 取这次传入的值。旧消息留在表里。新消息的 `parentId` 是空，不挂到上一条的 `childrenIds`。

记录 `3b1cd4dc-d1fb-4558-aaff-176269a0f910` 在 13:48 已被删除，已提交的 `chat` 表里没有这行。下面的图来自同一库 `webui.db-wal` 里删除前的最后一页。父对话是 `a7bd1c71-c652-4911-9aff-1943ab526097`。当时 `current_message_id` 是 `01d376c8-fdbe-4542-b0b2-b2575090457a`。

| 句子 | 消息 id | parentId | childrenIds |
|---|---|---|---|
| SC-ALT-A-1 | `32e58937-02ff-48d3-927f-980c9c2dbfd1` | 空 | 空 |
| SC-ALT-A-2 | `ee25cad0-a56c-4152-a19c-500aed78bd01` | 空 | 空 |
| SC-ALT-A-3 | `85173157-8ae4-4ff7-b312-527d10ad34f5` | 空 | 空 |
| SC-ALT-A-4 | `c6ff5b4e-1b49-4ab0-8e75-872119cae1c0` | 空 | 空 |
| SC-ALT-A-5 | `01d376c8-fdbe-4542-b0b2-b2575090457a` | 空 | 空 |

从 `currentId` 沿 `parentId` 往上，只有 SC-ALT-A-5。A-1 到 A-4 是另外四条根，不在这条链上。同一条记录上还有更早的根，`ok SC-A-2`、`ok SC-LATE`、`ok SC-STUCK`，同样是 `parentId` 为空。第二次写入是换掉 `currentId` 所在的那条链，不是在同一条链上追加。

浏览器 `localStorage` 键 `aside:a7bd1c71-c652-4911-9aff-1943ab526097` 的值仍是 `3b1cd4dc-d1fb-4558-aaff-176269a0f910`。父对话和这条记录都已不在库里，打开 `/c/3b1cd4dc-d1fb-4558-aaff-176269a0f910` 会回到首页，页面上看不到这五句。

这五行已经能判定，没有再复制记录去写。第二次旁路另开一条记录。`beginAside` 不再读 `aside:<父对话 id>`，同一次旁路里的后续保存仍写进刚建的那条。打开按钮仍指向最近一次新建的记录。

页面核对：父对话 `3c6c1d48-a237-4b79-8812-dab29860b407` 上连发两次旁路。第一次记录 `c6ecf830-3a4e-4bab-8323-de5f41613c53` 只有 `SC-NEW-A1`。第二次记录 `1acb88e0-5ba4-4ff6-a3d8-8c5af963d0f7` 只有 `SC-NEW-A2`。父对话消息里只有 `SC-NEW-PARENT`。
