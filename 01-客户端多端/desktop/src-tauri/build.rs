// Tauri 构建脚本（build.rs）：生成上下文与权限清单，仅在编译期运行。
fn main() {
    tauri_build::build();
}
