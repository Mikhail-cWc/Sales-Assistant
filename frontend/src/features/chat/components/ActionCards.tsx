import { TrendingUp, Truck, DollarSign, Search, BarChart2, AlertCircle, Package, ShoppingCart, FileText, Users, TrendingDown, Bell, HelpCircle } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useChatStore } from "../../../app/store";

interface CardData {
  id: number;
  title: string;
  category: string;
  text: string;
  icon: LucideIcon;
  color: string;
  iconColor: string;
}

const ROW1: CardData[] = [
  { id: 1,  title: "Воронка продаж",         category: "Аналитика",    text: "Покажи воронку продаж за последнюю неделю",                       icon: TrendingUp,   color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 2,  title: "Остатки на складе",      category: "Аналитика",    text: "Какие сейчас остатки моих товаров на складе?",                     icon: Package,      color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 3,  title: "Диагностика товара",     category: "Аналитика",    text: "Проведи полную диагностику моего товара",                          icon: Search,       color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 4,  title: "Топ товаров",            category: "Аналитика",    text: "Покажи мои товары с лучшими показателями продаж",                  icon: BarChart2,    color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 5,  title: "Поисковые запросы",      category: "Аналитика",    text: "По каким запросам покупатели находят мой товар?",                   icon: Search,       color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 6,  title: "FBO или FBS?",           category: "База знаний",  text: "В чём разница между FBO и FBS на Wildberries?",                    icon: Truck,        color: "#fffbeb", iconColor: "#d97706" },
  { id: 7,  title: "Найти мой товар",        category: "Каталог",      text: "Найди товар в моём каталоге",                                      icon: ShoppingCart,  color: "#eff6ff", iconColor: "#1d4ed8" },
  { id: 8,  title: "Комиссии WB",            category: "База знаний",  text: "Какие комиссии берёт Wildberries с продавцов?",                    icon: DollarSign,   color: "#fffbeb", iconColor: "#d97706" },
  { id: 9,  title: "Нужна ли поставка?",     category: "Аналитика",    text: "Проверь остатки и подскажи, нужна ли поставка",                    icon: Package,      color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 10, title: "Оптимизация карточки",   category: "Аналитика",    text: "Как улучшить карточку товара на основе поисковых данных?",          icon: FileText,     color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 11, title: "Динамика продаж",        category: "Аналитика",    text: "Покажи динамику продаж по дням за последнюю неделю",               icon: BarChart2,    color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 12, title: "Правила возвратов",      category: "База знаний",  text: "Как работают возвраты на Wildberries?",                             icon: AlertCircle,  color: "#fffbeb", iconColor: "#d97706" },
];

const ROW2: CardData[] = [
  { id: 13, title: "Почему упали продажи?",  category: "Аналитика",    text: "Почему у меня могли упасть продажи? Проведи диагностику",          icon: TrendingDown, color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 14, title: "Конверсия в заказы",     category: "Аналитика",    text: "Какая у меня конверсия из просмотров в заказы?",                   icon: TrendingUp,   color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 15, title: "Новости кабинета",       category: "Новости",      text: "Покажи последние новости из кабинета продавца",                    icon: Bell,         color: "#f5f0ff", iconColor: "#6d28d9" },
  { id: 16, title: "Требования к фото",      category: "База знаний",  text: "Какие требования к фотографиям товаров на WB?",                   icon: FileText,     color: "#fffbeb", iconColor: "#d97706" },
  { id: 17, title: "Найти по артикулу",      category: "Каталог",      text: "Найди информацию о товаре по артикулу",                            icon: Search,       color: "#eff6ff", iconColor: "#1d4ed8" },
  { id: 18, title: "Как повысить рейтинг?",  category: "База знаний",  text: "Как повысить рейтинг магазина на Wildberries?",                    icon: HelpCircle,   color: "#fffbeb", iconColor: "#d97706" },
  { id: 19, title: "Поисковая аналитика",    category: "Аналитика",    text: "Покажи отчёт по поисковой аналитике моих товаров",                 icon: BarChart2,    color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 20, title: "Логистика WB",           category: "База знаний",  text: "Как устроена логистика на Wildberries?",                            icon: Truck,        color: "#fffbeb", iconColor: "#d97706" },
  { id: 21, title: "Штрихкоды и GTIN",       category: "База знаний",  text: "Как работают штрихкоды и маркировка на WB?",                       icon: Package,      color: "#fffbeb", iconColor: "#d97706" },
  { id: 22, title: "Отчёт по продажам",      category: "Аналитика",    text: "Сформируй отчёт по продажам за последнюю неделю",                  icon: FileText,     color: "#fdf4fc", iconColor: "#cb11ab" },
  { id: 23, title: "Rich-контент",           category: "База знаний",  text: "Как добавить rich-контент в карточку товара?",                      icon: Users,        color: "#fffbeb", iconColor: "#d97706" },
  { id: 24, title: "Споры и претензии",      category: "База знаний",  text: "Как работает разрешение споров на Wildberries?",                    icon: AlertCircle,  color: "#fffbeb", iconColor: "#d97706" },
];

// Дублируем каждый ряд для бесшовного цикла
const ROW1_DOUBLED = [...ROW1, ...ROW1.map((c) => ({ ...c, id: c.id + 100 }))];
const ROW2_DOUBLED = [...ROW2, ...ROW2.map((c) => ({ ...c, id: c.id + 200 }))];

interface ActionCardProps extends CardData {
  onClick: (text: string) => void;
}

function ActionCard({ title, category, text, icon: Icon, color, iconColor, onClick }: ActionCardProps) {
  return (
    <button
      onClick={() => onClick(text)}
      className="flex-shrink-0 flex items-center gap-[8px] bg-white border border-[#e5e7eb] rounded-[10px] px-[10px] py-[8px] hover:border-[#cb11ab] hover:bg-[#fdf4fc] transition-[border-color,background-color] duration-150 cursor-pointer"
    >
      <div
        className="w-[28px] h-[28px] rounded-[6px] flex items-center justify-center flex-shrink-0"
        style={{ backgroundColor: color }}
      >
        <Icon size={14} style={{ color: iconColor }} />
      </div>
      <div className="flex flex-col items-start">
        <span className="text-[11px] font-semibold text-gray-800 whitespace-nowrap leading-tight">
          {title}
        </span>
        <span className="text-[10px] text-gray-400 whitespace-nowrap leading-tight">
          {category}
        </span>
      </div>
    </button>
  );
}

export function ActionCards() {
  const { createChat, sendMessage, isSending } = useChatStore();

  const handleClick = async (text: string) => {
    if (isSending) return;
    await createChat();
    await sendMessage(text);
  };

  return (
    <div className="relative overflow-hidden w-full">
      {/* Fog of war — left */}
      <div className="absolute inset-y-0 left-0 w-[80px] z-10 pointer-events-none" style={{ background: "linear-gradient(to right, #fafafa 40%, transparent)" }} />
      {/* Fog of war — right */}
      <div className="absolute inset-y-0 right-0 w-[80px] z-10 pointer-events-none" style={{ background: "linear-gradient(to left, #fafafa 40%, transparent)" }} />

      <div className="flex flex-col gap-[7px] py-[2px]">
        {/* Row 1 — scrolls left */}
        <div className="overflow-hidden">
          <div className="flex gap-[7px] animate-marquee-left">
            {ROW1_DOUBLED.map((card) => (
              <ActionCard key={card.id} {...card} onClick={handleClick} />
            ))}
          </div>
        </div>

        {/* Row 2 — scrolls right */}
        <div className="overflow-hidden">
          <div className="flex gap-[7px] animate-marquee-right">
            {ROW2_DOUBLED.map((card) => (
              <ActionCard key={card.id} {...card} onClick={handleClick} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
