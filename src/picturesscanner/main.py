import logging

from picturesscanner.ui import run_ui


def main():
    # Configure root logger to see everything
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    logger.info("Application starting...")
    run_ui()


if __name__ == "__main__":
    main()
