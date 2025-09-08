from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model

User = get_user_model()

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Signal to perform actions after a user is created or updated.
    """
    if created:
        # You can add any additional user profile creation logic here
        # For example, create a user profile or set default permissions
        pass

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """
    Signal to save the user profile whenever the user is saved.
    """
    # Ensure the user's email is used as the username
    if instance.email != instance.username:
        instance.username = instance.email
        # Avoid recursion by using update()
        User.objects.filter(pk=instance.pk).update(username=instance.email)
