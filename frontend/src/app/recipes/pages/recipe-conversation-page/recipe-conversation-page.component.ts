import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { ChatUiComponent } from '@roithme0/chat-ui/ui';
import { RecipePresentationComponent } from '../../components/recipe-presentation/recipe-presentation.component';
import { FoodstuffPresentationComponent } from '../../../foodstuffs/components/foodstuff-presentation/foodstuff-presentation.component';
import { NutritionCardComponent } from '../../../core/components/nutrition-card/nutrition-card.component';
import { RecipeConversationPageState } from './recipe-conversation-page.state';

@Component({
  selector: 'app-recipe-conversation-page',
  imports: [
    ChatUiComponent,
    RecipePresentationComponent,
    FoodstuffPresentationComponent,
    NutritionCardComponent,
    MatButtonModule,
    RouterLink,
  ],
  providers: [RecipeConversationPageState],
  templateUrl: './recipe-conversation-page.component.html',
  styleUrl: './recipe-conversation-page.component.scss',
})
export class RecipeConversationPageComponent {
  readonly state = inject(RecipeConversationPageState);

  canLeave(): boolean {
    return this.state.canLeave();
  }
}
