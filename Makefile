# the libraries of Zuluru do not accept PHP 8.4 of Debian 13: packages of deb.sury.org
PHP_VERSION = 8.3

COMMON_CONF = apache-credit

CREDIT_ANCHORTEXT = Zuluru Appliance

PHP_MEMORY_LIMIT = 256M
PHP_MAX_EXECUTION_TIME = 120
PHP_MAX_INPUT_VARS = 10000
PHP_POST_MAX_SIZE = 25M
PHP_UPLOAD_MAX_FILESIZE = 20M

include $(FAB_PATH)/common/mk/turnkey/lamp.mk
include $(FAB_PATH)/common/mk/turnkey.mk
