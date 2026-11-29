"""Failure and warning collection shared by every check."""


# ---------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.failures = []
        self.warnings = []

    def fail(self, check, message):
        self.failures.append("FAIL [%s] %s" % (check, message))

    def warn(self, check, message):
        self.warnings.append("WARN [%s] %s" % (check, message))
