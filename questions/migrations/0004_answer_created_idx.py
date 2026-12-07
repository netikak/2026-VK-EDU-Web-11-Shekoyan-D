from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('questions', '0003_question_search_gin')]

    operations = [
        migrations.AddIndex(
            model_name='answer',
            index=models.Index(fields=['created_at'], name='answer_created_idx'),
        ),
    ]
