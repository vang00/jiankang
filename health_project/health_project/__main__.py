"""健康项目主入口文件

支持命令行参数：
- --reload: 开启自动重载（默认关闭）
- --port: 指定端口号（默认8000）

示例：
  # 生产模式运行（无重载，绑定0.0.0.0）
  python -m health_project
  
  # 开发模式运行（开启重载）
  python -m health_project --reload
  
  # 指定端口运行
  python -m health_project --port 8080
"""
import argparse
import uvicorn

from health_project import app


def main():
    """主函数，解析命令行参数并启动服务"""
    # 创建参数解析器
    parser = argparse.ArgumentParser(
        description="健康项目服务启动器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  # 生产模式运行（无重载，绑定0.0.0.0）
  python -m health_project
  
  # 开发模式运行（开启重载）
  python -m health_project --reload
  
  # 指定端口运行
  python -m health_project --port 8080
        """
    )
    
    # 添加命令行参数
    parser.add_argument(
        "--reload",
        action="store_true",
        default=False,
        help="开启自动重载（默认关闭）"
    )
    
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="指定端口号（默认8000）"
    )
    
    # 解析参数
    args = parser.parse_args()
    
    # 配置uvicorn
    uvicorn_config = {
        "app": "health_project:app",
        "host": "0.0.0.0",  # 生产环境绑定到0.0.0.0
        "port": args.port,
        "reload": args.reload,
        "workers": 1 if args.reload else 2  # 开发模式使用1个worker，生产模式使用2个
    }
    
    # 打印启动信息
    print(f"启动健康项目服务...")
    print(f"- 主机: {uvicorn_config['host']}")
    print(f"- 端口: {uvicorn_config['port']}")
    print(f"- 自动重载: {'开启' if uvicorn_config['reload'] else '关闭'}")
    print(f"- 工作进程: {uvicorn_config['workers']}")
    print()
    
    # 启动服务
    uvicorn.run(**uvicorn_config)


if __name__ == "__main__":
    main()