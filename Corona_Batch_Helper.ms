/* ============================================================================
   ArchStruct 3D - Corona Batch Helper
   ----------------------------------------------------------------------------
   БЕЗОПАСНОСТЬ:
   Скрипт НЕ меняет настройки рендера, разрешение, позиции и параметры камер.
   Он ТОЛЬКО заполняет стандартный список Batch Render (batchRenderMgr).
   Совместим с Corona Renderer и стандартными камерами 3ds Max.
   ============================================================================ */

macroScript CoronaBatchHelper
    category:"ArchStruct3D"
    toolTip:"Автосохранение рендеров по папкам"
    buttonText:"BatchCam"
(
    rollout roCoronaBatch "Автосохранение камер (.jpg)" width:350
    (
        -- --- Состояние окна ---
        local folderPath = ""
        local prefix = ""

        -- --- Помощники ---
        fn stripTrailingSlashes p =
        (
            local s = p
            while s.count > 1 and (s[s.count] == "\\" or s[s.count] == "/") do
                s = substring s 1 (s.count - 1)
            s
        )

        fn capitalizeFirst s =
        (
            if s == undefined or s.count == 0 then return ""
            if s.count == 1 then return (toUpper s)
            (toUpper (substring s 1 1)) + (substring s 2 (s.count - 1))
        )

        fn pad3 n =
        (
            local s = n as string
            while s.count < 3 do s = "0" + s
            s
        )

        -- Компаратор сортировки камер по имени (по возрастанию)
        fn cmpName a b = (stricmp a.name b.name)

        -- --- Интерфейс ---
        label lblInfo "Папка комнаты:" align:#left offset:[-8,0]

        label lblPath "не выбрана" align:#left offset:[-8,0]

        button btnPick "Выбрать папку комнаты..." width:320 height:30

        label lblPrefix "Префикс: —" align:#left offset:[-8,0]

        button btnFill "Заполнить Batch Render (.jpg)" width:320 height:40

        -- --- Выбор папки ---
        on btnPick pressed do
        (
            local picked = getSavePath caption:"Выберите папку комнаты (например, hall или kitchen-gost)"
            if picked != undefined do
            (
                folderPath = stripTrailingSlashes picked

                -- Имя самой конечной папки, первая буква -> верхний регистр
                local lastName = filenameFromPath folderPath
                prefix = capitalizeFirst lastName

                lblPath.text = folderPath
                lblPrefix.text = "Префикс: " + prefix
            )
        )

        -- --- Заполнение списка Batch Render ---
        on btnFill pressed do
        (
            if folderPath == "" then
            (
                messageBox "Сначала выберите папку комнаты!" title:"ArchStruct 3D"
                return false
            )

            -- Находим камеры сцены, строго исключая цели (Targetobject)
            local cams = for obj in objects where \
                (superclassof obj == camera and classof obj != Targetobject) collect obj

            if cams.count == 0 then
            (
                messageBox "В сцене не найдены камеры!" title:"ArchStruct 3D"
                return false
            )

            -- Сортировка камер по имени по возрастанию
            sort cams cmpName

            -- Очищаем старые задачи Batch Render
            while batchRenderMgr.numViews > 0 do
                batchRenderMgr.DeleteView 1

            -- Создаём задачу для каждой камеры
            for i = 1 to cams.count do
            (
                local cam = cams[i]
                local view = batchRenderMgr.CreateView cam
                view.enabled = true
                view.outputFilename = folderPath + "\\" + prefix + "_" + (pad3 i) + ".jpg"
            )

            -- Открываем стандартное окно Batch Render для проверки и запуска
            actionMan.executeAction 0 "40807"
        )
    )

    -- Показ окна при нажатии кнопки
    if roCoronaBatch.open do
        destroyDialog roCoronaBatch
    createDialog roCoronaBatch
)
