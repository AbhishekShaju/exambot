from django.apps import AppConfig


class ExambotConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'exambot'
    
    def ready(self):
        # Import and set up signals
        import exambot.signals  # noqa
