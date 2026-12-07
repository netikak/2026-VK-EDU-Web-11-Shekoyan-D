from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('questions', '0002_alter_profile_avatar')]

    operations = [
        migrations.AddIndex(
            model_name='question',
            index=GinIndex(
                SearchVector('title', config='russian') + SearchVector('text', config='russian'),
                name='question_search_gin',
            ),
        ),
    ]
