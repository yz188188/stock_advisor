"""
Stock Advisor 主入口
AI驱动的A股投资顾问系统
"""

import sys
import argparse
from datetime import datetime

import schedule
import time

from src.utils.config import get_config
from src.utils.logger import setup_logger, get_logger
from src.scheduler.tasks import StockAdvisorTask

# 初始化日志
setup_logger()
logger = get_logger()


def run_once():
    """运行一次完整流程"""
    logger.info("=" * 60)
    logger.info("Starting Stock Advisor - Single Run")
    logger.info("=" * 60)

    try:
        task = StockAdvisorTask()
        report_path = task.run_full_pipeline()
        logger.info(f"Report generated: {report_path}")
        return report_path
    except Exception as e:
        logger.error(f"Failed to run pipeline: {e}", exc_info=True)
        return None


def run_scheduler():
    """运行定时调度"""
    config = get_config()
    schedule_times = config.schedule_times

    logger.info("=" * 60)
    logger.info("Starting Stock Advisor - Scheduler Mode")
    logger.info(f"Schedule times: {', '.join(schedule_times)}")
    logger.info("=" * 60)

    # 注册定时任务
    for time_str in schedule_times:
        schedule.every().day.at(time_str).do(run_once)
        logger.info(f"Scheduled task at {time_str}")

    logger.info("Scheduler started. Press Ctrl+C to stop.")

    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # 每分钟检查一次
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Stock Advisor - AI驱动的A股投资顾问系统'
    )
    parser.add_argument(
        'mode',
        choices=['run', 'schedule'],
        help='运行模式: run (单次运行) 或 schedule (定时运行)'
    )
    parser.add_argument(
        '--version',
        action='version',
        version='Stock Advisor 1.0.0'
    )

    args = parser.parse_args()

    # 显示欢迎信息
    print("\n" + "=" * 60)
    print("  Stock Advisor - AI驱动的A股投资顾问系统")
    print("  Version 1.0.0")
    print("=" * 60 + "\n")

    # 根据模式运行
    if args.mode == 'run':
        run_once()
    elif args.mode == 'schedule':
        run_scheduler()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Program interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Program failed: {e}", exc_info=True)
        sys.exit(1)
