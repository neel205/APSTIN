class ApstinError(Exception):
    """Custom exception class for APSTIN specific errors."""
    def __init__(self, message, category=None):
        self.message = message
        self.category = category
        super().__init__(self.message)
