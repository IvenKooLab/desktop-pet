# Antigravity、TRAE 国内版与豆包工作

在源码仓库根目录运行下列命令，Windows 可将 python3 换成 py -3。每条命令只打印本机配置，不修改助手设置。保留源码目录和 Python 环境，移动后重新生成。已有配置请合并，保留其他插件的处理器。

```sh
python3 adapters/agent_hook.py --config antigravity
python3 adapters/agent_hook.py --config trae
python3 adapters/agent_hook.py --config doubao-work
```

- [Google Antigravity](https://antigravity.google/docs/hooks/?tab=ide) 将 comi-pet 组加入 ~/.gemini/config/hooks.json 顶层。模型调用前显示工作中，工具运行时显示名称，工具报错短暂提醒，Stop 结束本轮。
- [TRAE 国内版](https://docs.trae.cn/ide_hook-configuration-reference) 将生成的 hooks 按事件追加到 ~/.trae-cn/hooks.json 的 hooks 下，新文件可直接使用完整输出。提交提示、工具调用、确认请求和本轮结束会更新状态。
- [豆包工作](https://open.doubao.com/document/plugin-docs-center/getting-started/what-is-plugin) 仅提供个人插件调用的命令表，不可直接作为 hooks.json 使用。将 start、wait、stop、fail 对应命令分别绑定到插件实际支持的开始、等待用户、结束、失败环节。不支持的环节留空。当前共用一个本地会话，无法区分多个豆包任务。未验证客户端自动触发。

重新加载助手，在可米的「工作联动」中查看来源。发起一次读文件任务，观察工作中和结束后的空闲状态。未收到事件时检查路径、配置和 Hooks 开关。移除新增命令即可停用。

仅传来源、状态、会话与工具标识及工具名，不保存提示词、参数、回复或报错正文。不会批准操作。Stop 仅表示结束。超过 4 Mi 字符的输入可能被忽略。以上通过本地事件回放，尚未完成真实客户端验收。

## English

Run the commands above from the source checkout. Merge the printed Antigravity group into ~/.gemini/config/hooks.json or append TRAE China handlers by event in ~/.trae-cn/hooks.json. Reload the host and try a file read. Keep Python and the checkout in place. Doubao Work prints individual commands for personal plugins, not an installable configuration. Bind only supported events. All Doubao tasks share one local session. Tested with simulated events only. No prompts, tool arguments or replies are stored.
