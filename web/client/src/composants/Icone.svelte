<script>
  // De petits traits, a la place des emojis : memes reperes, meme couleur que la carte.
  const T = { doc: 'M4 2h6l3 3v9H4zM6 8h5M6 11h5', mise: 'M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2M8 5v6M6 6.500h3.200M6 9.500h3.200', gain: 'M2 11l4-4 3 3 5-6M10 4h4v4', attendu: 'M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2M8 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4',
    dashboard: 'M2 2h5v6H2zM9 2h5v4H9zM9 8h5v6H9zM2 10h5v4H2z', calendrier: 'M2 4h12v10H2zM2 7h12M5 2v3M11 2v3', balle: 'M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2M3.500 4.500c3 1.500 3 5.500 0 7M12.500 4.500c-3 1.500-3 5.500 0 7', direct: 'M8 7a1 1 0 1 0 0 2 1 1 0 0 0 0-2M5 5a4 4 0 0 0 0 6M11 5a4 4 0 0 1 0 6M3 3a7 7 0 0 0 0 10M13 3a7 7 0 0 1 0 10',
    horloge: 'M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2M8 4.500V8l2.500 1.500', liste: 'M2 4h.1M2 8h.1M2 12h.1M5 4h9M5 8h9M5 12h9', joueur: 'M8 3a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5M3 14c0-3 2-4.500 5-4.500s5 1.500 5 4.500', baisse: 'M2 4l4 4 3-3 5 7M10 12h4V8', serveur: 'M2 2.500h12v4.500H2zM2 9h12v4.500H2zM4.500 4.800h.1M4.500 11.300h.1', sante: 'M1 8h3l2-5 3 10 2-5h4',
    menu: 'M2 4h12M2 8h12M2 12h12', sortir: 'M6 2H3v12h3M7 8h7M11 5l3 3-3 3', relire: 'M13 8a5 5 0 1 1-1.500-3.500M13 2v3h-3', alerte: 'M8 2l6 11H2zM8 6v3.500M8 11.300h.1', ok: 'M2.500 8.500l3.500 3.500 7.500-8', fermer: 'M3 3l10 10M13 3L3 13', haut: 'M4 10l4-4 4 4', bas: 'M4 6l4 4 4-4', droite: 'M6 4l4 4-4 4', gauche: 'M10 4L6 8l4 4', plus: 'M3 8h.1M8 8h.1M13 8h.1', croix: 'M8 3v10M3 8h10', moins: 'M3 8h10', filtre: 'M2 4.500h12M4.500 8h7M7 11.500h2', euro: 'M12.500 4a5 5 0 1 0 0 8M2.500 6.700h7M2.500 9.300h6', coupe: 'M5 2.500h6v4a3 3 0 0 1-6 0zM5 3.500H2.800c0 2.500 1 3.500 2.400 3.700M11 3.500h2.200c0 2.500-1 3.500-2.400 3.700M8 9.500v2.500M5.500 13.500h5' };
  let { nom, taille = 16, trait = 1.6 } = $props();
</script>

<svg width={taille} height={taille} viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width={trait} stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d={T[nom]} /></svg>

<style> svg { flex: none; } </style>
