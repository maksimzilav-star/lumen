package dev.lumen;

public enum Module {
    FPS("FPS", "HUD", true),
    PING("Пинг", "HUD", true),
    COORDS("Координаты", "HUD", true),
    ARMOR("Броня", "HUD", true),
    EFFECTS("Эффекты", "HUD", true),
    KEYS("Клавиши", "HUD", true),
    HITMARKER("Хитмаркер", "Визуал", true),
    HIT_PARTICLES("Частицы удара", "Визуал", true),
    TRAIL("След", "Визуал", false),
    HALO("Нимб", "Визуал", false),
    CROSSHAIR("Свой прицел", "Визуал", false),
    ZOOM("Зум (C)", "Удобства", true),
    FULLBRIGHT("Ночное зрение", "Удобства", false),
    AUTOSPRINT("Автоспринт", "Удобства", false),
    MENU("Своё главное меню", "Интерфейс", true);

    public final String title;
    public final String category;
    private final boolean byDefault;

    Module(String title, String category, boolean byDefault) {
        this.title = title;
        this.category = category;
        this.byDefault = byDefault;
    }

    public boolean on() {
        return Lumen.config.enabled.getOrDefault(name(), byDefault);
    }

    public void toggle() {
        Lumen.config.enabled.put(name(), !on());
    }
}
