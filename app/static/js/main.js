// Инициализация EasyMDE для Markdown редакторов
document.addEventListener('DOMContentLoaded', function() {
    // Настройки для EasyMDE
    const easyMDEOptions = {
        spellChecker: false,
        placeholder: 'Введите текст...',
        toolbar: [
            'bold', 'italic', 'heading', '|',
            'quote', 'unordered-list', 'ordered-list', '|',
            'link', 'image', '|',
            'preview', 'side-by-side', 'fullscreen', '|',
            'guide'
        ],
        status: ['lines', 'words', 'cursor'],
        minHeight: '200px'
    };

    // Инициализация для формы рецепта
    const descriptionField = document.getElementById('description');
    const ingredientsField = document.getElementById('ingredients');
    const stepsField = document.getElementById('steps');
    const reviewTextField = document.getElementById('review-text');

    let descriptionEditor, ingredientsEditor, stepsEditor, reviewEditor;

    if (descriptionField) {
        descriptionEditor = new EasyMDE({ element: descriptionField, ...easyMDEOptions });
    }
    if (ingredientsField) {
        ingredientsEditor = new EasyMDE({ element: ingredientsField, ...easyMDEOptions });
    }
    if (stepsField) {
        stepsEditor = new EasyMDE({ element: stepsField, ...easyMDEOptions });
    }
    if (reviewTextField) {
        reviewEditor = new EasyMDE({ element: reviewTextField, ...easyMDEOptions });
    }

    // Обработчик отправки формы для синхронизации данных EasyMDE
    const form = document.querySelector('form');
    if (form) {
        form.addEventListener('submit', function(e) {
            // Синхронизируем данные из EasyMDE в оригинальные textarea
            if (descriptionEditor) {
                descriptionField.value = descriptionEditor.value();
                // Показываем поле для валидации
                descriptionField.style.display = 'block';
                descriptionField.setAttribute('required', 'required');
            }
            if (ingredientsEditor) {
                ingredientsField.value = ingredientsEditor.value();
                ingredientsField.style.display = 'block';
                ingredientsField.setAttribute('required', 'required');
            }
            if (stepsEditor) {
                stepsField.value = stepsEditor.value();
                stepsField.style.display = 'block';
                stepsField.setAttribute('required', 'required');
            }
            if (reviewEditor) {
                reviewTextField.value = reviewEditor.value();
                reviewTextField.style.display = 'block';
                reviewTextField.setAttribute('required', 'required');
            }
        });
    }
}); 