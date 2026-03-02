# config 包：集中管理项目配置
# 做什么：对外暴露 settings 单例，供各模块读取环境变量和常量
# 为什么：避免在代码中散落 os.getenv，便于测试与多环境部署

from config.settings import settings

__all__ = ["settings"]
