from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("backend", "0001_initial"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="transaction",
            options={"ordering": ["created_on", "id"]},
        ),
        migrations.AlterField(
            model_name="transaction",
            name="bought_at",
            field=models.DecimalField(
                decimal_places=18,
                help_text="Required. The price at which you made the trade.",
                max_digits=38,
                verbose_name="price",
            ),
        ),
        migrations.AlterField(
            model_name="transaction",
            name="quantity",
            field=models.DecimalField(
                decimal_places=18,
                help_text="Required. The quantitiy of the coin you traded.",
                max_digits=38,
                verbose_name="qtty",
            ),
        ),
    ]
