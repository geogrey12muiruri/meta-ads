from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="metaconnection",
            name="ad_account_name",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="metaconnection",
            name="ad_account_currency",
            field=models.CharField(blank=True, max_length=8),
        ),
    ]
