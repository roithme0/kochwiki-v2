import { Routes } from '@angular/router';
import { HomePageComponent } from './core/pages/home-page/home-page.component';
import { AuthGuard } from './core/classes/auth-guard';
import { recipeConversationLeaveGuard } from './recipes/conversation/recipe-conversation-leave.guard';

export const routes: Routes = [
  {
    path: '',
    component: HomePageComponent,
    title: 'Home',
    canActivate: [AuthGuard],
  },
  {
    path: 'profile',
    loadComponent: () =>
      import('./core/pages/profile-page/profile-page.component').then(
        ({ ProfilePageComponent }) => ProfilePageComponent,
      ),
    title: 'Profil',
    canActivate: [AuthGuard],
  },
  {
    path: 'foodstuffs',
    loadComponent: () =>
      import('./foodstuffs/pages/foodstuffs-page/foodstuffs-page.component').then(
        ({ FoodstuffsPageComponent }) => FoodstuffsPageComponent,
      ),
    title: 'Lebensmittel',
    canActivate: [AuthGuard],
  },
  {
    path: 'foodstuffs/:id',
    loadComponent: () =>
      import('./foodstuffs/pages/foodstuff-detail-page/foodstuff-detail-page.component').then(
        ({ FoodstuffDetailPageComponent }) => FoodstuffDetailPageComponent,
      ),
    title: 'Lebensmittel',
    canActivate: [AuthGuard],
  },
  {
    path: 'recipes',
    canActivate: [AuthGuard],
    children: [
      {
        path: '',
        loadComponent: () =>
          import('./recipes/pages/recipes-page/recipes-page.component').then(
            ({ RecipesPageComponent }) => RecipesPageComponent,
          ),
        title: 'Rezepte',
      },
      {
        path: ':lineageId/versions/:recipeVersionId/improve',
        loadComponent: () =>
          import('./recipes/pages/recipe-conversation-page/recipe-conversation-page.component').then(
            ({ RecipeConversationPageComponent }) =>
              RecipeConversationPageComponent,
          ),
        title: 'Rezept verbessern',
        canDeactivate: [recipeConversationLeaveGuard],
      },
      {
        path: ':lineageId/versions/:recipeVersionId',
        loadComponent: () =>
          import('./recipes/pages/recipe-page/recipe-page.component').then(
            ({ RecipePageComponent }) => RecipePageComponent,
          ),
        title: 'Rezeptversion',
      },
      {
        path: ':lineageId',
        loadComponent: () =>
          import('./recipes/pages/recipe-page/recipe-page.component').then(
            ({ RecipePageComponent }) => RecipePageComponent,
          ),
        title: 'Rezept',
      },
    ],
  },
  {
    path: 'signed-out',
    loadComponent: () =>
      import('./core/pages/signed-out-page/signed-out-page.component').then(
        ({ SignedOutPageComponent }) => SignedOutPageComponent,
      ),
    title: 'Abgemeldet',
  },
  { path: '**', redirectTo: '', pathMatch: 'full' },
];
