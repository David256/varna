"""
Some things for the logging
"""

import logging

from colored import Back, Fore, Style

CODENAME = 'varna'


# VARNA_TAG = f'[{Fore.blue}{CODENAME}{Style.reset}]'
# INFO_TAG = f'[{Fore.cyan}info{Style.reset}]'
# WARN_TAG = f'[{Fore.yellow}warn{Style.reset}]'
# ERROR_TAG = f'[{Fore.red}error{Style.reset}]'
# CRITICAL_TAG = f'[{Fore.magenta}critical{Style.reset}]'
# DEBUG_TAG = f'[{Fore.light_green}debug{Style.reset}]'


class ColorableFormatter(logging.Formatter):
    """
    ColoredFormatter class.
    """

    def __init__(self, use_color: bool) -> None:
        super().__init__()
        self.use_color = use_color
        if self.use_color:
            self.VARNA_TAG = f'[{Fore.blue}{CODENAME}{Style.reset}]'
            self.INFO_TAG = f'[{Fore.cyan}info{Style.reset}]'
            self.WARN_TAG = f'[{Fore.yellow}warn{Style.reset}]'
            self.ERROR_TAG = f'[{Fore.red}error{Style.reset}]'
            self.CRITICAL_TAG = f'[{Fore.magenta}critical{Style.reset}]'
            self.DEBUG_TAG = f'[{Fore.light_green}debug{Style.reset}]'
        else:
            self.VARNA_TAG = f'[{CODENAME}]'
            self.INFO_TAG = '[info]'
            self.WARN_TAG = '[warn]'
            self.ERROR_TAG = '[error]'
            self.CRITICAL_TAG = '[critical]'
            self.DEBUG_TAG = '[debug]'

    def format(self, record):
        """Apply a format to a message.

        Args:
            record (LogRecord): The log record.
        """
        message = record.getMessage()
        if self.use_color:
            name = f'{Fore.light_gray}{Back.cyan} {record.name} {Style.reset}'
        else:
            name = f'{record.name}'

        tag = '[log]'

        text_message = f'{message}'

        if record.levelname == 'INFO':
            tag = self.INFO_TAG
            if self.use_color:
                text_message = f'{Style.italic}{message}{Style.reset}'
        elif record.levelname == 'WARNING':
            tag = self.WARN_TAG
            if self.use_color:
                text_message = f'{Style.underline}{message}{Style.reset}'
        elif record.levelname == 'ERROR':
            tag = self.ERROR_TAG
            if self.use_color:
                text_message = (
                    f'{Style.blink}{Fore.light_red}{message}{Style.reset}'
                )
        elif record.levelname == 'CRITICAL':
            tag = self.CRITICAL_TAG
            if self.use_color:
                text_message = f'{Back.light_red}{message}{Style.reset}'
        elif record.levelname == 'DEBUG':
            tag = self.DEBUG_TAG
            if self.use_color:
                text_message = f'{Fore.dark_gray}{message}{Style.reset}'
        else:
            text_message = f'{message}'

        text = f'{name} {tag}'

        # Set the date
        current_date = self.formatTime(record, '%Y-%m-%d %H:%M:%S')
        text += f' [{current_date}]'

        # Add the module
        module = record.module
        text += f' ({module})'

        text += f': {text_message}'

        return text


class VarnaLogger(logging.getLoggerClass()):  # type: ignore[misc]
    """VarnaLogger"""

    def __init__(self, name: str, level: int | str = 0) -> None:
        super().__init__(name, level)
        formatter = ColorableFormatter(use_color=True)
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        self.addHandler(handler)
        self.file: logging.FileHandler | None = None

    def set_file(self, file_path: str | None):
        if self.file:
            self.removeHandler(self.file)
            self.file.close()
            self.file = None

        if file_path:
            self.file = logging.FileHandler(file_path, encoding='utf-8')
            self.file.setFormatter(ColorableFormatter(use_color=False))
            self.addHandler(self.file)


logger = VarnaLogger(CODENAME)
logger.setLevel(logging.DEBUG)

if __name__ == '__main__':
    logger.info('info')
    logger.debug('debug')
    logger.warning('warning')
    logger.error('error')
    logger.critical('critical')
