"""人工检查相框及供电并重启设备后，按停机编号解除服务端保护。"""

import argparse

from .config import Settings
from .services.publishing import PublishError, Publishing


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checked-attempt", required=True, type=int, help="已检查的停机执行编号")
    args = parser.parse_args()
    settings = Settings.from_env()
    if not settings.database.is_file():
        parser.error("未找到现有数据库")
    service = Publishing.from_settings(settings)
    if service is None:
        parser.error("未启用发布")
    try:
        service.resume_after_inspection(args.checked_attempt)
    except PublishError as error:
        parser.error(str(error))
    print("已解除本次停机保护，等待相框按正常间隔检查目标。")


if __name__ == "__main__":
    main()
