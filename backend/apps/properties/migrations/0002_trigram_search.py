from django.contrib.postgres.indexes import GinIndex
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("properties", "0001_initial"),
        # Depends on the trigram extension enabled in the customers app.
        ("customers", "0002_trigram_search"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="property",
            index=GinIndex(
                name="property_address_trgm",
                fields=["address_line1"],
                opclasses=["gin_trgm_ops"],
            ),
        ),
    ]
