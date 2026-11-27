# C05 第二笔 · 把宿主目录挂到 /logs 后，日志应该写到哪里？

用户把宿主机上的空目录 `host-logs/` 挂到沙箱的 `/logs`。Oracle 要写第一行日志时，两个名字指向同一份文件：

```text
Agent 打开       /logs/agent/oracle.txt
宿主机对应       host-logs/agent/oracle.txt
```

**这笔改动要让 Dressage 在 Agent 动手前建好 `agent/`，在 Trial 结束时收回 Agent 实际写出的文件。** 基线为 C05 第一笔 `8f51d19`，目标为 Harbor 0.26.0。第二笔已在升级工作树通过环境回归，待独立评审，尚未提交。

## ① 旧版怎样让 Agent 写日志？升级后漏了哪一步？

在 Harbor 0.18.0，`Trial._agent_env_mounts` 直接给出三条绑定，分别用于 Agent 日志、Verifier 日志和发布产物，再追加用户的挂载。只看 Agent 这一条：

```text
Harbor 给出     宿主 trials/t1/agent/  →  沙箱 /logs/agent/
Dressage 准备  可写的宿主源目录和沙箱里的挂载点，再把这对路径交给 bwrap
Agent 写入     /logs/agent/oracle.txt
宿主可读       trials/t1/agent/oracle.txt（同一份文件）
```

旧版 Dressage `3e3142f` 的 `start()` 对可写宿主源执行 `mkdir`，对只读宿主源检查目录已存在。到了 Harbor 0.26.0，关闭自动挂载时可以只绑定用户指定的 `/logs`，Harbor 仍要求沙箱里有 `/logs/agent`。这就把“绑定父目录”和“建好子目录”分成了两件事。

第一笔遇到没有宿主挂载的输出，就在沙箱自己的文件树里建目录。现在用户显式挂了整个 `/logs`，第一笔会跳过 `/logs/agent`，而空的 `host-logs/` 里也没有 `agent/`。实测只要提前建好三个输出子目录，同一道题就能收回 `solved` 并得到奖励 1。[版本对照](../../../investigations/02-output-mounts/c05-mount-experiments.md#mounted-parent-trial)

<a id="mount-path-fix"></a>

## ② 在哪里建目录，Agent 才能写进去？

**让 `start()` 按 Agent 会看到的挂载布局建目录。** 沿着这道题看，Harbor 声明 `/logs/agent`，用户绑定的是它的父目录 `/logs`。Dressage 先准备可写绑定的宿主源，再检查只读源。随后它把 `/logs/agent` 交给一个短命的 bwrap 进程。该进程挂上和 Agent 相同的目录，执行 `mkdir`。返回后才把环境标为已启动。

下面摘自 `dressage/integrations/harbor/environment.py` 的 `DressageEnvironment.start()`，省略了输入校验。

```python
mount = self._mount_root(path)
if mount is None:
    _rootfs_path(self._rootfs, path).mkdir(parents=True, exist_ok=True)
elif path != mount:
    mounted_outputs.append((str(path), str(mount)))

# After collecting the declared output directories:
nested_binds = any(self._mount_root(target.parent) for target in self._harbor_mounts)
if mounted_outputs or nested_binds:
    await self._run_file_helper(["prepare", json.dumps(mounted_outputs)], write_scope=_LOGS)
```

在本例中，`mounted_outputs` 包含 `("/logs/agent", "/logs")`。三个输出目录一起准备，只启动一次辅助进程。某个只读入口要靠同一轮的可写入口先建目录时，`bwrap_files.prepare_outputs()` 会等其他可写输出准备好后，再检查这个入口。若所有剩余目标都无法准备，就把实际路径和错误交回 `start()`。默认 Trial 的 `/logs` 没有宿主绑定，直接在沙箱自己的文件树里建目录。

**为什么多了 `bwrap_files.py`？** Harbor 用 `import_path` 加载 `environment.py` 里的 `DressageEnvironment`。上面调用的 `_run_file_helper()` 属于这个后端。它把同目录下的 `bwrap_files.py` 只读挂到 `/run/bwrap-files.py`，再让 bwrap 里的 Python 运行它。这样脚本里的 `mkdir` 和复制操作看到的就是 Agent 实际使用的挂载。单独放一个文件是 Dressage 这次的实现选择，沙箱只需 Python 标准库就能运行它。

## ③ 为什么收日志也要用这份挂载布局？

假设父目录里原来有一份旧 `data`，用户又把另一份目录挂到 `/logs/agent/view`。Agent 打开 `/logs/agent/view/data`，读到的是子挂载里的新文件。Trial 收尾时调用 `download_dir("/logs/agent", ...)`。如果在宿主机上直接复制父目录，收到的就是旧文件。

```text
Agent 读取                 /logs/agent/view/data       → visible
Harbor 回收整个目录         download_dir("/logs/agent")  → view/data 的字节也是 visible
```

`DressageEnvironment._transfer()` 处理单个文件和整个目录。有显式或自动宿主绑定时，`/logs` 下的传输用 bwrap 重建同一套挂载，由 Linux 查找路径。下载时以只读方式打开沙箱数据。回归还把 `updated` 上传回去，验证只有子挂载中的文件发生变化。

## ④ 哪些情况证明改对了？

| 给沙箱的配置 | 修后实际结果 |
| --- | --- |
| 父挂载有 `view/agent`，覆盖 `view` 的子挂载里没有，`agent` 是指向它的链接 | 启动报出 `/logs/agent`，Agent 不会拿到一个缺目录却标为就绪的环境。 |
| `/logs` 只读，`alias` 指向单独挂成可写的 `/logs/writer` | 启动成功，`alias/run` 实际建在可写的 `writer/` 里。 |
| 链接通过子挂载 `view/..` 回到父目录 | 沙箱内 `cat` 和 `download_file()` 都读到父目录中的相同字节。 |
| 把上一行的 `view` 换成缺失路径或普通文件 | 沙箱读取和下载都失败，宿主目标没有生成。 |

## ⑤ 这笔改动验到哪里了？

**升级工作树的 `test_environment.py` 共 29 项通过。** 验收用的是完整 `Trial.run()`。同一道 Oracle 题分别使用默认配置和空的可写 `/logs` 父挂载，两次回收的 `agent/oracle.txt` 都有 `solved`，verifier 都返回 `{"reward": 1}`。显式挂载时，还核对了宿主日志和 Trial 回收日志的逐字节相等。

第二笔的实现和测试已可一起评审，尚未提交。默认 Harbor 集成套件还剩 C06 的旧版本断言失败。历史回归、复跑命令、整仓测试限制和本机启动开销见[本轮实测记录](../../../investigations/02-output-mounts/c05-mount-experiments.md#mounted-namespace-result)。
