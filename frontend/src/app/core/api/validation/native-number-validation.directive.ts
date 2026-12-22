import {
  Directive,
  ElementRef,
  forwardRef,
  HostListener,
  inject,
} from '@angular/core';
import {
  NG_VALIDATORS,
  type ValidationErrors,
  type Validator,
} from '@angular/forms';

@Directive({
  selector: 'input[appNativeNumberValidation]',
  providers: [
    {
      provide: NG_VALIDATORS,
      useExisting: forwardRef(() => NativeNumberValidationDirective),
      multi: true,
    },
  ],
})
export class NativeNumberValidationDirective implements Validator {
  private readonly field = inject<ElementRef<HTMLInputElement>>(ElementRef);

  private validatorChanged: () => void = () => undefined;

  validate(): ValidationErrors | null {
    return this.field.nativeElement.validity.badInput
      ? { badInput: true }
      : null;
  }

  registerOnValidatorChange(callback: () => void): void {
    this.validatorChanged = callback;
  }

  @HostListener('input') onInput(): void {
    this.validatorChanged();
  }
}
