# 徒步地球客户端说明（归档入口）

共享客户端：Web/H5、Android/iOS、小程序和 Tauri 桌面端。当前目录说明见 [01-客户端多端/README.md](../README.md)。

- [桌面系统定位、导航与轨迹能力](../desktop/README.md)
- 原生桌面定位：`01-客户端多端/desktop/src-tauri/src/location.rs`
- 共享定位订阅：`01-客户端多端/app/src/services/location.ts`
- 客户端首页：`01-客户端多端/app/src/components/ExploreGlobe.vue`
- 唯一开发仓库：https://github.com/hiking-earth/Satoshi-Yamano
- 网站源码位于同一仓库根目录（`01-客户端多端/pc-web/`）；`01-客户端多端/` 是统一项目的客户端模块。
- 主站：https://tubudiqiu.nanyuai.top/
- 备用站：https://hiking-earth.nanyu20050927.chatgpt.site

从 `main` 获取经过检查并合并的版本。开发分支、本机未提交内容、安装包、部署和真机验收是不同状态；请核对提交及发布清单，勿将旧包当作当前实现。
