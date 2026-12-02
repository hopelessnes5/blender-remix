<p align="center"><a href="../README.md">English</a> · <b>Русский</b></p>

<h1 align="center">Remix Toolkit для Blender</h1>

<p align="center"><em>Открывайте захваты RTX Remix в Blender и экспортируйте замены в свой мод.</em></p>

<p align="center">
  <a href="https://github.com/hopelessnes5/blender-remix/releases/latest"><img src="https://img.shields.io/github/v/release/hopelessnes5/blender-remix?label=version" alt="Latest version"></a>
  <a href="https://github.com/hopelessnes5/blender-remix/commits/dev/"><img src="https://img.shields.io/github/last-commit/hopelessnes5/blender-remix/dev?label=last%20commit" alt="Last commit on dev"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Wine-64748b" alt="Windows and Wine">
  <img src="https://img.shields.io/badge/format-OpenUSD-3fb950" alt="OpenUSD">
</p>

<p align="center">
  <a href="#быстрый-старт">Быстрый старт</a> ·
  <a href="PARITY.ru.md">Паритет</a> ·
  <a href="PLUGIN_PIPELINE.ru.md">Пайплайн</a> ·
  <a href="https://github.com/hopelessnes5/blender-remix/issues">Проблемы</a>
</p>

## За 30 секунд

Импортируйте захват, измените меши, материалы или свет в Blender и экспортируйте замены в целевой подслой мода Remix. Аддон использует встроенные в Blender библиотеки OpenUSD и работает без отдельных RTX Remix Toolkit, Omniverse Kit и фоновых сервисов.

| Что нужно сделать | Где это сделать |
| --- | --- |
| Открыть захват | Импорт в панели **RTX Remix** |
| Заменить меши или свет | **Export Selected Meshes/Lights** |
| Заменить материал | **Export Selected Materials** |
| Скрыть или восстановить захваченный меш | **Hide Selected Meshes** / **Restore Hidden Meshes** |
| Посмотреть изменения мода в Blender | **Apply Mod File Changes** (экспериментально) |

## Быстрый старт

### Установка

Нужен Blender 4.0+ под Windows (или Wine в Linux). В ZIP релиза уже включён `texconv`.

1. Скачайте [последний релиз](https://github.com/hopelessnes5/blender-remix/releases).
2. В Blender: `Edit > Preferences > Add-ons > Install...` → `rtx_remix_importer.zip`.
3. Включите **Remix Toolkit for Blender**.

При установке из исходников положите `texconv.exe` в `rtx_remix_importer/texconv/` и установите папку `rtx_remix_importer`. Если Blender не видит изменения кода, удалите папки `__pycache__` и перезапустите его.

### Экспорт первой замены

1. Откройте панель **RTX Remix** на боковой панели 3D Viewport (`N`) и импортируйте захват.
2. Укажите файл мода (`mod.usda`) и целевой подслой.
3. Разместите замены и нажмите `Export Selected Meshes/Lights` или `Export Selected Materials`.
4. `Hide Selected Meshes` / `Restore Hidden Meshes` скрывают захваченную геометрию без экспорта.

`Export Settings` управляет масштабом, наследованием материала, кодировкой нормалей и каталогами вывода. Параметры `Hide Target Mesh` и `Auto Apply Transforms` в интерфейсе скрыты (поведение сохранено по правилам экспорта). Скан списка захватов выполняется однократно при загрузке сцены; панели `Exported Assets` и `Asset Processing` объединены в сворачиваемую секцию **Legacy**. Подробности о mesh-light и shaping в рантайме: [REMIX_RUNTIME_LIGHTS.ru.md](REMIX_RUNTIME_LIGHTS.ru.md). Все записи идут в активный целевой слой.

## Упаковка текстур RTXIO

После экспорта мода откройте **Project → Pack RTXIO Textures** и при необходимости
выберите размер частей. Команда автоматически запускает упаковщик из папки
`rtxio_bin` аддона и сохраняет `mod.pkg` и его части рядом с активным USD-файлом
мода. USD-слои и исходные DDS сохраняются.

## Ограничения

- Скиннинг-геометрия и импорт не-USD ресурсов (FBX/OBJ/glTF) не поддерживаются.
- `Apply Mod File Changes` — экспериментальная функция.
- Меш с несколькими материалами экспортируется отдельными USD-мешами.

## Благодарности

На основе оригинального *Remix Toolkit for Blender* от sambow23; форк сопровождает [hopelessnes5](https://github.com/hopelessnes5/). Порты кода NVIDIA сохраняют заголовки атрибуции Apache-2.0.

В этом проекте используется код, сгенерированный ИИ. Проект независим от NVIDIA. RTX Remix, RTX Remix Toolkit и материалы AperturePBR принадлежат NVIDIA.
