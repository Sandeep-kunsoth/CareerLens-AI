import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AtsChecker } from '../ats-checker/ats-checker';

@Component({
  selector: 'app-home',
  imports: [RouterLink, AtsChecker],
  templateUrl: './home.html',
  styleUrl: './home.scss',
})
export class Home {}
