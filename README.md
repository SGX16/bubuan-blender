# 步步安 · 宠物助行器参数化建模

整理自 P02.1 概念设计中的个人建模部分。把车架、前后支撑、卷收结构和导轨按部件分组，用同一套几何参数生成三种状态，方便检查空间关系。

## 先看运动轨迹

[source/path02.py](source/path02.py) 在 X–Z 平面上构造螺旋轨迹，用采样点间距离累加弧长，二分查找后插值得到位置和转角。导轨在切点连接直线段。`pose(index, fraction)` 以 23 毫米为间距布置 16 个单元，展开比例取 0 到 1。

```sh
cd source
python -c "from path02 import pose; print(pose(0, 0), pose(0, 1))"
cd ..
```

## 生成模型

在单独的 Python 3.11 环境中，从仓库根目录运行。脚本会初始化一个空的 Blender 场景，建议从命令行启动独立进程。重复运行会覆盖同名输出。

```sh
python -m pip install -r requirements.txt
python source/model.py
```

[建模脚本](source/model.py) 使用毫米作为尺寸单位。`model/` 下生成 `P021_walk.blend`、`P021_one_leaf.blend`、`P021_rest.blend` 和 `Bubuan_P021.glb`。`images/` 存放三个视角一致的渲染结果。环境变量 `P021_SAMPLES` 控制最终渲染采样数。

公开内容限建模与轨迹计算脚本。模型用于设计展示，未进行承载、结构强度或动物适配验证。
