// 山野智途桌面端入口（src-tauri/src/main.rs）
// 职责：启动 Tauri 2 窗口并加载打包好的 uni-app H5 页面（3D 地球首页 + 规划 / 路线 / 装备 / 足垫 / 行程 / 账号）；
// 前端在 Tauri 源下会自动把 /api 请求指向 https://shanyezhitu.nanyuai.top（可用 VITE_API_BASE 覆盖）。
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("启动山野智途桌面端失败");
}
