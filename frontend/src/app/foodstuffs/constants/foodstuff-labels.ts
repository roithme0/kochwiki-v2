import type {
  FoodstuffCategory,
  FoodstuffCreate,
  Unit,
} from '../../core/api/generated';
import { nutritionLabels } from '../../core/constants/nutrition-labels';

export const foodstuffFieldLabels = {
  name: 'Name',
  brand: 'Marke',
  details: 'Details',
  unit: 'Einheit',
  category: 'Kategorie',
  ...nutritionLabels,
} satisfies Record<Exclude<keyof FoodstuffCreate, 'imageId'>, string>;

const unitLabels = {
  G: 'Gramm',
  ML: 'Milliliter',
  PIECE: 'Stück',
} satisfies Record<Unit, string>;

export const foodstuffUnitChoices = Object.entries(unitLabels).map(
  ([value, label]) => ({ value, label }),
);

export const foodstuffCategoryChoices: readonly {
  value: FoodstuffCategory;
  label: string;
}[] = [
  { value: 'FRUIT', label: 'Obst' },
  { value: 'VEGETABLES', label: 'Gemüse' },
  { value: 'EGGS_AND_DAIRY', label: 'Eier & Milch' },
  { value: 'COLD_CUTS_AND_CHEESE', label: 'Aufschnitt & Käse' },
  { value: 'BREAD_SPREADS_AND_CEREALS', label: 'Brot, Aufstrich & Cerealien' },
  { value: 'PANTRY_AND_SPECIALTIES', label: 'Vorratskammer & Spezialitäten' },
  { value: 'FROZEN', label: 'Tiefkühl' },
  { value: 'SPICES', label: 'Gewürze' },
  { value: 'BEVERAGES', label: 'Getränke' },
];
