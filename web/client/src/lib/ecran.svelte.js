// Assez large pour montrer la fiche a cote de la liste ? Sinon elle glisse par-dessus.
import { MediaQuery } from 'svelte/reactivity';
export const large = new MediaQuery('(min-width: 1101px)');
