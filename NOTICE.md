# NOTICE / 来源声明

本目录是对以下开源项目的**修改版本**，并非原创项目：

- 项目名称：Palyul（简易词云生成器）
- 原始作者：Coin Chiang
- 原始仓库：https://gitee.com/coinchiang/palyul
- 原始许可证：木兰宽松许可证，第 2 版（Mulan Permissive Software License, Version 2）

## 授权依据

木兰宽松许可证第 2 版第 1 条授予复制、使用、修改、分发的权利；第 4 条要求再分发时向接收者提供许可证副本，并保留软件中的版权、商标、专利及免责声明。

据此，本目录：

- 完整保留原始 `LICENSE` 文件全文，未作任何修改；
- 保留源代码与文档中原有的版权及声明信息；
- 在 `README.md` 中显著标明原项目地址、原作者与许可证。

## 本目录的修改内容

| 文件 | 修改 |
| --- | --- |
| `src/model.py` | 新增 `shape` 参数（默认 `Rectangle`） |
| `src/controller.py` | 新增 `resolveMask()` 与 `makeEllipseMask()`，按所选形状生成蒙版 |
| `src/view.py` | 界面新增 `Shape` 单选组（`Rectangle` / `Ellipse`），`Mask` 模式下自动禁用 |
| `README.md` | 增补来源声明与本目录改动说明 |

除上述文件外，其余代码、资源文件（`resource/`）与依赖清单均保持原样。

## 免责声明

本修改版本由第三方维护，与原作者无关；原作者不对本目录的改动提供任何担保或技术支持。使用风险由使用者自行承担，详见 `LICENSE` 第 5 条。
