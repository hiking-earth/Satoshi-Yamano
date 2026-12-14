# 接口契约

这里维护可独立使用的社交和探索类型，分别见 `social.ts` 和 `explore.ts`。带有路线核验或轨迹处理逻辑的类型与对应实现一起维护在 `产品代码/客户端/shared/types/`。客户端云函数与网络协议代码位于 `产品代码/客户端/app/cloudfunctions/` 和 `产品代码/客户端/shared/network/`。
