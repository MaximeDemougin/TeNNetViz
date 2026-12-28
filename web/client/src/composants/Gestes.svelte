<script>
  const L = [['👉', 'Glisse de côté', 'page suivante'], ['👇', 'Tire vers le bas', 'actualiser'], ['✋', 'Appui long', 'le détail'], ['🎾', 'Dans une fiche', 'glisse au pari suivant']];
</script>

<dl>{#each L as [e, geste, effet] (geste)}<div><dt><span class="emo" data-e={e} aria-hidden="true"></span>{geste}</dt><dd>{effet}</dd></div>{/each}</dl>

<style> dl { display: grid; } div { display: flex; justify-content: space-between; align-items: center; gap: 12px; min-height: 38px; } dt { font-weight: 600; white-space: nowrap; } dd { color: var(--e2); text-align: right; } </style>
