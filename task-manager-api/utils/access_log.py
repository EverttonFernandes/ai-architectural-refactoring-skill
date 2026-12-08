import logging


class SafeAccessLog(logging.Filter):
    def filter(self, record):
        # Werkzeug's HTTP handler prefixes request records with address and timestamp.
        if not isinstance(record.msg, str) or " - - [" not in record.msg:
            return True
        if record.msg.rstrip().endswith('"%s" %s %s') and isinstance(record.args, tuple) and len(record.args) == 3:
            status = str(record.args[1])
            record.msg = "Resposta HTTP %s"
            record.args = (status if len(status) == 3 and status.isascii() and status.isdecimal() else "-",)
        else:
            record.msg = "Falha ao processar requisição HTTP"
            record.args = ()
        return True


safe_access_log = SafeAccessLog()


def configure_access_logs():
    logging.getLogger("werkzeug").addFilter(safe_access_log)
