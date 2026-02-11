from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('qumail', '0004_users_private_key_alter_users_public_key'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='users',
            name='private_key',
        ),
    ]
