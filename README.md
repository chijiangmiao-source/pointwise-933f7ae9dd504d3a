# 应变标定台交接盘

采录站签收一条采样，离站复核员领取最近一次交出的盘。站内当前采样可以领先于已交盘。每盘的指定槽是一个64字节扇区。位号从首字节最低位起递增。复测样例在第17项取23，这里“第17项”对应 Python 下标16。

## 使用

从工程根目录使用 Python 3.8 或更新版本。`Station(directory)` 打开或创建站库，同一目录同一时刻只有一个活动站实例，实例可供多个线程使用。`sign(values)` 签收并返回流水号。`snapshot()` 返回固定读点，有样时 `point.values` 是按采集顺序排列的元组，`point.reading()` 给出读数。`issue(defects, event)` 交出开工时的采样并返回其流水号。空站交盘返回 `None`。`defects` 是至多两个 `(位号, 固定值)` 对。无故障事件时可省略 `event`。`station.carrier.port(flip)` 领取离站设备读口，空盘返回 `None`，`flip` 是设备在本次读中翻转的一个位号或 `None`。`inspect_port(port)` 启动离站读头并返回 `Observation`，其中 `reading.values` 是原值，`reading.span` 是峰峰值，`bytes_read` 是读口实际交出的字节数。拒读时 `reading` 为 `None`。

## 运行

`python3 -m unittest discover -v` 执行完整回归。`python3 -m unittest -v tests.test_station` 可单跑普通业务。`python3 -m strain_store.demo` 展示零点样在台架和两个中断点的读数。`python3 -m strain_store.demo --check` 对同一次演练执行严格业务核对。演练自行创建站库和子进程，杀掉的是演练自己启动的工作进程。`half` 事件发生时已向未交出的盘实写并同步32字节，`durable` 事件发生时新盘已持久确认且调用尚未返回。原目录接班后还会再交一次复测样并冷开复核。

`.pointwise-runtime.json` 登记公共运行入口。`setup` 是准备命令列表，`verify` 和 `demo` 各是一条从工程根目录执行的参数数组。
