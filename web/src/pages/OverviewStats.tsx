// The S9 stat cards (Stage 18 Phase 2, step 2): the D67 Enterprise .stats grid (preview CSS: .stats, .stat, .stathead,
// .staticon, .statval, .statfoot; renderOverview line 75). One section per card, named by its label. The verdict cards
// carry the verdict's icon and colour from the shipped VerdictPill (never colour alone: the label says the verdict).
import Icon, { type IconName } from '../components/Icon'
import type { StatCard } from '../overview/figures'

const ICON: Record<StatCard['key'], IconName> = { total: 'wave', synthetic: 'alert', uncertain: 'help', authentic: 'shieldcheck' }

function Card({ card }: { card: StatCard }) {
  const id = `stat-${card.key}`
  return (
    <section className={`panel stat stat-${card.key}`} aria-labelledby={id} data-testid={id}>
      <div className="stat-head">
        <h2 id={id}>{card.label}</h2>
        <span className="stat-icon">
          <Icon name={ICON[card.key]} size={16} />
        </span>
      </div>
      <p className="stat-value num">{card.value}</p>
      {card.footer !== null && <p className="stat-foot num">{card.footer}</p>}
    </section>
  )
}

export default function OverviewStats({ cards }: { cards: readonly StatCard[] }) {
  return (
    <div className="stats">
      {cards.map((card) => (
        <Card key={card.key} card={card} />
      ))}
    </div>
  )
}
