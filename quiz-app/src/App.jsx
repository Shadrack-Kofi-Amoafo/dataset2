import { useCallback, useEffect, useRef, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  Clock3,
  Compass,
  Copyright,
  Eye,
  Flag,
  Gauge,
  Lightbulb,
  LockKeyhole,
  MapPin,
  MessageCircle,
  RotateCcw,
  Shield,
  Sparkles,
  Timer,
  Trophy,
  X,
  Zap,
} from 'lucide-react'
import questions from './data/questions.json'

const LESSONS = [
  { id: 1, short: 'Computer ethics', title: 'The Foundations of Computer Ethics', description: 'Ethics, values, integrity and responsible decisions', icon: Lightbulb, color: 'coral' },
  { id: 2, short: 'Professional duties', title: 'Ethical Duties of IT Workers and Users', description: 'Professional responsibility, access and safe practice', icon: LockKeyhole, color: 'gold' },
  { id: 3, short: 'Cybercrime', title: 'Computer and Internet Crime', description: 'Cybercrime, common attacks and incident response', icon: Shield, color: 'violet' },
  { id: 4, short: 'Privacy', title: 'Data Privacy and Responsible Information Handling', description: 'Personal data, privacy principles and safeguards', icon: Eye, color: 'blue' },
  { id: 5, short: 'Expression', title: 'Freedom of Expression in the Digital Age', description: 'Expression, moderation and responsible sharing', icon: MessageCircle, color: 'green' },
  { id: 6, short: 'Intellectual property', title: 'Intellectual Property Rights in Computing', description: 'Copyright, Creative Commons and licensing', icon: Copyright, color: 'pink' },
  { id: 7, short: 'Software practice', title: 'Ethical Practices in Software Development', description: 'Fair, secure and accessible software', icon: Gauge, color: 'blue' },
  { id: 8, short: 'Digital society', title: 'The Social and Economic Impact of IT', description: 'Digital access and technology’s social impact', icon: Compass, color: 'gold' },
  { id: 9, short: 'Digital footprints', title: 'Digital Footprints and Social Networking', description: 'Online identity, privacy and reputation', icon: MapPin, color: 'coral' },
]

const LESSON_COUNTS = Object.fromEntries(LESSONS.map((lesson) => [lesson.id, questions.filter((item) => item.lesson === lesson.id).length]))
const TOTAL_QUESTIONS = questions.length
const TIMER_PRESETS = [5, 10, 15, 20]
const QUESTION_COUNTS = [5, 10, 20]

function readStats() {
  try {
    const saved = JSON.parse(window.localStorage.getItem('study-route-stats') || '{}')
    return {
      sessions: Number(saved.sessions) || 0,
      bestScore: Number(saved.bestScore) || 0,
      lastScore: Number(saved.lastScore) || 0,
      byLesson: saved.byLesson && typeof saved.byLesson === 'object' ? saved.byLesson : {},
    }
  } catch {
    return { sessions: 0, bestScore: 0, lastScore: 0, byLesson: {} }
  }
}

function formatTime(seconds) {
  const safe = Math.max(0, Math.floor(seconds))
  const minutes = Math.floor(safe / 60)
  const remainder = safe % 60
  return `${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`
}

function shuffle(list) {
  const result = [...list]
  for (let index = result.length - 1; index > 0; index -= 1) {
    const swapIndex = Math.floor(Math.random() * (index + 1))
    ;[result[index], result[swapIndex]] = [result[swapIndex], result[index]]
  }
  return result
}

function BrandMark() {
  return (
    <span className="brand-mark" aria-hidden="true">
      <span />
      <span />
      <span />
    </span>
  )
}

function Header({ phase, onHome, onExit }) {
  return (
    <header className="topbar">
      <button className="brand-button" onClick={phase === 'quiz' ? onExit : onHome} aria-label="Study Route home">
        <BrandMark />
        <span className="brand-copy">
          <strong>study route</strong>
          <small>PROFESSIONAL COMPUTING</small>
        </span>
      </button>
      <div className="topbar-right">
        <span className="local-badge"><span className="status-dot" /> Your progress stays on this device</span>
        <span className="avatar-mark">PC</span>
      </div>
    </header>
  )
}

function TimerToggle({ enabled, setEnabled }) {
  return (
    <button
      className={`switch ${enabled ? 'is-on' : ''}`}
      type="button"
      role="switch"
      aria-checked={enabled}
      onClick={() => setEnabled((value) => !value)}
    >
      <span className="switch-knob" />
    </button>
  )
}

function LessonCard({ lesson, selected, onClick, count, score }) {
  const Icon = lesson.icon
  return (
    <button className={`lesson-card ${selected ? 'selected' : ''}`} onClick={onClick} aria-pressed={selected}>
      <div className="lesson-card-top">
        <span className={`lesson-icon ${lesson.color}`}><Icon size={19} strokeWidth={1.9} /></span>
        <span className="lesson-num">{String(lesson.id).padStart(2, '0')}</span>
      </div>
      <div className="lesson-card-copy">
        <span className="lesson-short">{lesson.short}</span>
        <span className="lesson-title">{lesson.title}</span>
        <span className="lesson-desc">{lesson.description}</span>
      </div>
      <div className="lesson-card-bottom">
        <span>{count} questions</span>
        {score > 0 ? <span className="lesson-score"><Trophy size={12} /> Best {score}%</span> : <span className="card-arrow"><ArrowUpRight size={16} /></span>}
      </div>
    </button>
  )
}

function SessionSetup({
  selectedLesson,
  setSelectedLesson,
  timerEnabled,
  setTimerEnabled,
  durationMinutes,
  setDurationMinutes,
  questionCount,
  setQuestionCount,
  availableCount,
  onStart,
}) {
  const selectedName = selectedLesson === 'all' ? 'All lesson routes' : `Notes ${selectedLesson} · ${LESSONS.find((item) => item.id === selectedLesson)?.short}`
  return (
    <aside className="setup-card">
      <div className="setup-heading">
        <div>
          <span className="eyebrow"><Compass size={13} /> BUILD YOUR SESSION</span>
          <h2>Set your pace.</h2>
        </div>
        <div className="setup-icon"><Zap size={19} fill="currentColor" /></div>
      </div>
      <div className="setup-route-row">
        <div className="route-marker"><span /><span /></div>
        <div className="route-labels"><span className="muted-label">YOUR ROUTE</span><strong>{selectedName}</strong></div>
        <span className="route-count">{availableCount}</span>
      </div>

      <div className="setting-block">
        <div className="setting-label-row">
          <div className="setting-label"><span className="setting-symbol"><BookOpen size={15} /></span><span><strong>Question count</strong><small>Choose how far to go</small></span></div>
        </div>
        <div className="segmented-control count-control" role="group" aria-label="Question count">
          {QUESTION_COUNTS.map((count) => (
            <button key={count} className={questionCount === count ? 'active' : ''} onClick={() => setQuestionCount(count)} disabled={availableCount < count}>
              {count}
            </button>
          ))}
          <button className={questionCount === 'all' ? 'active' : ''} onClick={() => setQuestionCount('all')}>All</button>
        </div>
        <p className="setting-caption">{questionCount === 'all' ? `${availableCount} questions in this route` : `Up to ${Math.min(questionCount, availableCount)} questions this round`}</p>
      </div>

      <div className="setting-divider" />

      <div className="timer-setting-head">
        <div className="setting-label"><span className="setting-symbol timer-symbol"><Timer size={15} /></span><span><strong>Countdown timer</strong><small>Keep it relaxed or race the clock</small></span></div>
        <TimerToggle enabled={timerEnabled} setEnabled={setTimerEnabled} />
      </div>
      {timerEnabled ? (
        <div className="timer-controls">
          <div className="timer-value"><Clock3 size={15} /><strong>{durationMinutes}</strong><span>min</span><span className="timer-estimate">{Math.round(durationMinutes / Math.max(1, Math.min(questionCount === 'all' ? availableCount : questionCount, availableCount)) * 60)} sec / question</span></div>
          <input
            aria-label="Quiz timer duration in minutes"
            className="timer-range"
            type="range"
            min="1"
            max="60"
            step="1"
            value={durationMinutes}
            onChange={(event) => setDurationMinutes(Number(event.target.value))}
            style={{ '--range-progress': `${((durationMinutes - 1) / 59) * 100}%` }}
          />
          <div className="preset-row" aria-label="Quick timer presets">
            {TIMER_PRESETS.map((minutes) => <button key={minutes} className={durationMinutes === minutes ? 'preset active' : 'preset'} onClick={() => setDurationMinutes(minutes)}>{minutes} min</button>)}
          </div>
        </div>
      ) : (
        <div className="no-timer-note"><span className="no-timer-icon"><Check size={13} /></span><span><strong>No timer</strong><small>Take your time — there’s no countdown.</small></span></div>
      )}

      <button className="start-button" onClick={onStart}>
        <span>Start quiz</span><span className="start-button-icon"><ArrowRight size={18} /></span>
      </button>
      <p className="setup-footnote">You can change your route or timer before you begin.</p>
    </aside>
  )
}

function Home({
  selectedLesson,
  setSelectedLesson,
  timerEnabled,
  setTimerEnabled,
  durationMinutes,
  setDurationMinutes,
  questionCount,
  setQuestionCount,
  onStart,
  stats,
}) {
  const availableCount = selectedLesson === 'all' ? TOTAL_QUESTIONS : LESSON_COUNTS[selectedLesson]
  return (
    <main className="page-shell home-page">
      <section className="hero-card">
        <div className="hero-content">
          <div className="hero-kicker"><span className="kicker-line" /> YOUR NEXT STUDY STOP</div>
          <h1>Small steps.<br /><span>Big brain energy.</span></h1>
          <p>Turn your professional computing notes into a quick, focused quiz. Pick a topic, set a timer, and see how far you’ve come.</p>
          <div className="hero-meta">
            <span><BookOpen size={14} /> 9 lesson routes</span>
            <span><CircleHelp size={14} /> {TOTAL_QUESTIONS} questions</span>
          </div>
          <button className="hero-cta" onClick={() => document.getElementById('choose-route')?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>
            Choose a lesson <ArrowDownRightIcon size={17} />
          </button>
        </div>
        <div className="hero-visual" aria-hidden="true">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="map-label map-label-top"><span className="map-dot orange" />START HERE</div>
          <div className="map-path"><span className="map-pin pin-a" /><span className="path-dash" /><span className="path-dash" /><span className="path-dash" /><span className="path-dash" /><span className="map-pin pin-b"><span /></span></div>
          <div className="route-ticket">
            <span className="ticket-label">NEXT STOP</span>
            <strong>{selectedLesson === 'all' ? 'Foundations of ethics' : LESSONS.find((item) => item.id === selectedLesson)?.short}</strong>
            <span className="ticket-sub">{selectedLesson === 'all' ? 'Your learning route starts here' : `Notes ${selectedLesson} · ${availableCount} questions`}</span>
            <span className="ticket-arrow"><ArrowUpRight size={16} /></span>
          </div>
          <div className="hero-orb"><Sparkles size={24} /></div>
          <div className="map-label map-label-bottom"><span className="map-dot lime" />YOU’RE IN THE DRIVER’S SEAT</div>
        </div>
        <div className="hero-bottom-note"><span className="hero-bottom-icon"><ShieldCheckIcon size={15} /></span> No accounts. No pressure. Just practice.</div>
      </section>

      <section className="stats-strip" aria-label="Your study stats">
        <div className="stat-tile"><span className="stat-icon coral-bg"><BookOpen size={16} /></span><span className="stat-value">{TOTAL_QUESTIONS}</span><span className="stat-label">practice questions</span></div>
        <div className="stat-tile"><span className="stat-icon violet-bg"><Compass size={16} /></span><span className="stat-value">09</span><span className="stat-label">lessons to explore</span></div>
        <div className="stat-tile"><span className="stat-icon gold-bg"><Trophy size={16} /></span><span className="stat-value">{stats.sessions ? `${stats.bestScore}%` : '—'}</span><span className="stat-label">personal best</span></div>
        <div className="stat-tile"><span className="stat-icon green-bg"><Timer size={16} /></span><span className="stat-value">Your pace</span><span className="stat-label">timer on or off</span></div>
      </section>

      <section className="content-layout" id="choose-route">
        <div className="lessons-section">
          <div className="section-head">
            <div>
              <span className="eyebrow"><MapPin size={13} /> PICK A DESTINATION</span>
              <h2>Choose your route.</h2>
              <p>Start with one lesson or cruise through the full collection.</p>
            </div>
            <button className={`all-lessons-pill ${selectedLesson === 'all' ? 'active' : ''}`} onClick={() => setSelectedLesson('all')}>
              <Sparkles size={14} /> All lessons <ChevronDown size={13} />
            </button>
          </div>
          <div className="lesson-grid">
            {LESSONS.map((lesson) => (
              <LessonCard
                key={lesson.id}
                lesson={lesson}
                selected={selectedLesson === lesson.id}
                onClick={() => setSelectedLesson(lesson.id)}
                count={LESSON_COUNTS[lesson.id]}
                score={Number(stats.byLesson[lesson.id]?.bestScore) || 0}
              />
            ))}
          </div>
          <div className="route-footer"><span className="route-footer-line" /><span>Pick a card to focus your quiz on that lesson.</span><span className="route-footer-line" /></div>
        </div>
        <SessionSetup
          selectedLesson={selectedLesson}
          setSelectedLesson={setSelectedLesson}
          timerEnabled={timerEnabled}
          setTimerEnabled={setTimerEnabled}
          durationMinutes={durationMinutes}
          setDurationMinutes={setDurationMinutes}
          questionCount={questionCount}
          setQuestionCount={setQuestionCount}
          availableCount={availableCount}
          onStart={onStart}
        />
      </section>

      <section className="gentle-banner">
        <span className="gentle-icon"><Lightbulb size={18} /></span>
        <div><strong>Just learning? There’s no rush.</strong><span>Switch the timer off and work through the questions at your own pace.</span></div>
        <ArrowUpRight size={17} className="gentle-arrow" />
      </section>
      <footer className="site-footer"><span>STUDY ROUTE <span className="footer-dot">/</span> PROFESSIONAL COMPUTING</span><span>Made for curious minds. Progress is saved on this device.</span></footer>
    </main>
  )
}

function Quiz({
  runQuestions,
  currentIndex,
  setCurrentIndex,
  answers,
  setAnswers,
  timerEnabled,
  setTimerEnabled,
  timeLeft,
  onRequestFinish,
  onExit,
  durationMinutes,
}) {
  const question = runQuestions[currentIndex]
  const answeredCount = Object.keys(answers).filter((id) => runQuestions.some((item) => item.id === id)).length
  const progress = ((currentIndex + 1) / runQuestions.length) * 100
  const lesson = LESSONS.find((item) => item.id === question.lesson)
  const urgent = timerEnabled && timeLeft <= 60

  return (
    <main className="page-shell quiz-page">
      <div className="quiz-toolbar">
        <button className="back-link" onClick={onExit}><ArrowLeft size={16} /> Back to routes</button>
        <div className="quiz-toolbar-right">
          <span className="toolbar-count"><span className="status-dot" /> Session in progress</span>
          {timerEnabled ? (
            <div className={`live-timer ${urgent ? 'urgent' : ''}`}>
              <Timer size={16} /><span className="timer-readout">{formatTime(timeLeft)}</span>
              <button className="timer-disable" title="Turn timer off for this quiz" onClick={() => setTimerEnabled(false)}>Turn off</button>
            </div>
          ) : (
            <div className="live-timer untimed"><Clock3 size={15} /><span>No timer</span></div>
          )}
        </div>
      </div>

      <section className="quiz-intro-card">
        <div className="quiz-intro-main">
          <div className="quiz-label"><span className={`mini-lesson-icon ${lesson?.color}`}><lesson.icon size={13} /></span> NOTES {String(question.lesson).padStart(2, '0')} <span className="label-divider">/</span> {lesson?.short.toUpperCase()}</div>
          <h1>Stay curious.<br /><span>One question at a time.</span></h1>
        </div>
        <div className="quiz-progress-panel">
          <div className="progress-topline"><span>YOUR PROGRESS</span><strong>{String(currentIndex + 1).padStart(2, '0')}<small> / {String(runQuestions.length).padStart(2, '0')}</small></strong></div>
          <div className="progress-track"><span style={{ width: `${progress}%` }} /></div>
          <div className="progress-subline"><span>{answeredCount} answered</span><span>{runQuestions.length - answeredCount} to go</span></div>
        </div>
      </section>

      <div className="quiz-layout">
        <section className="question-card" aria-live="polite">
          <div className="question-card-top"><span className="question-type"><CircleHelp size={13} /> SINGLE CHOICE</span><span className="question-position">QUESTION {String(currentIndex + 1).padStart(2, '0')}</span></div>
          <h2>{question.prompt}</h2>
          <p className="question-hint">Choose the best answer, then move on. You can come back to any question.</p>
          <div className="answer-list" role="radiogroup" aria-label="Answer choices">
            {question.options.map((option, index) => {
              const isSelected = answers[question.id] === index
              return (
                <button key={`${question.id}-${index}`} className={`answer-option ${isSelected ? 'selected' : ''}`} role="radio" aria-checked={isSelected} onClick={() => setAnswers((previous) => ({ ...previous, [question.id]: index }))}>
                  <span className="answer-letter">{String.fromCharCode(65 + index)}</span>
                  <span className="answer-text">{option}</span>
                  <span className="answer-check">{isSelected ? <Check size={16} /> : <span />}</span>
                </button>
              )
            })}
          </div>
          <div className="question-card-footer">
            <button className="secondary-button" onClick={() => setCurrentIndex((index) => Math.max(0, index - 1))} disabled={currentIndex === 0}><ChevronLeft size={16} /> Previous</button>
            {currentIndex < runQuestions.length - 1 ? (
              <button className="primary-button" onClick={() => setCurrentIndex((index) => Math.min(runQuestions.length - 1, index + 1))}>Next question <ChevronRight size={16} /></button>
            ) : (
              <button className="primary-button" onClick={onRequestFinish}><Flag size={15} /> Finish quiz</button>
            )}
          </div>
        </section>

        <aside className="question-map-card">
          <div className="map-card-heading"><span><strong>Question map</strong><small>Tap a number to jump</small></span><span className="map-counter">{answeredCount}/{runQuestions.length}</span></div>
          <div className="question-map-grid">
            {runQuestions.map((item, index) => {
              const answered = answers[item.id] !== undefined
              return <button key={item.id} className={`map-number ${index === currentIndex ? 'current' : ''} ${answered ? 'answered' : ''}`} aria-label={`Go to question ${index + 1}${answered ? ', answered' : ', not answered'}`} aria-current={index === currentIndex ? 'step' : undefined} onClick={() => setCurrentIndex(index)}>{index + 1}</button>
            })}
          </div>
          <div className="map-legend"><span><i className="legend-dot current-dot" /> Current</span><span><i className="legend-dot answered-dot" /> Answered</span></div>
          <div className="map-help"><Lightbulb size={14} /><span>{timerEnabled ? `${durationMinutes} minute${durationMinutes === 1 ? '' : 's'} was set for this session. You can turn the timer off at any time.` : 'Timer is off for this session. Take your time and move through the questions at your own pace.'}</span></div>
          <button className="finish-link" onClick={onRequestFinish}>Finish and see results <ArrowUpRight size={15} /></button>
        </aside>
      </div>
      <p className="quiz-privacy-note"><LockKeyhole size={12} /> Your answers are kept in this session and are not sent to a server.</p>
    </main>
  )
}

function Results({ result, runQuestions, answers, onRetake, onHome }) {
  const accuracy = result.total ? Math.round((result.correct / result.total) * 100) : 0
  const message = accuracy >= 90 ? 'Brilliant work — you know this route well.' : accuracy >= 70 ? 'Nice ride. You’ve got a solid handle on this.' : accuracy >= 45 ? 'Good practice. A quick notes review will help it stick.' : 'Every round is progress. Give it another go when you’re ready.'

  return (
    <main className="page-shell results-page">
      <button className="back-link result-back" onClick={onHome}><ArrowLeft size={16} /> Back to routes</button>
      <section className="results-hero">
        <div className="results-copy">
          <span className="eyebrow"><Trophy size={14} /> SESSION COMPLETE</span>
          <h1>{result.expired ? 'Time’s up.' : 'You made it.'}<br /><span>{accuracy >= 70 ? 'That was a good run.' : 'Every answer counts.'}</span></h1>
          <p>{message}</p>
          <div className="result-chips"><span><CheckCircle2 size={14} /> {result.correct} correct</span><span><Clock3 size={14} /> {formatTime(result.elapsed)}</span></div>
          <div className="results-actions"><button className="primary-button" onClick={onRetake}><RotateCcw size={16} /> Try another round</button><button className="secondary-button" onClick={onHome}>Choose a lesson <ArrowRight size={15} /></button></div>
        </div>
        <div className="score-ring" style={{ '--score': `${accuracy}%` }}>
          <div className="score-ring-inner"><span>YOUR SCORE</span><strong>{accuracy}<small>%</small></strong><span>{result.correct} / {result.total} correct</span></div>
        </div>
      </section>
      <section className="result-metrics">
        <div className="result-metric"><span className="metric-icon green-bg"><CheckCircle2 size={16} /></span><strong>{result.correct}</strong><span>Correct answers</span></div>
        <div className="result-metric"><span className="metric-icon coral-bg"><X size={16} /></span><strong>{result.incorrect}</strong><span>To review</span></div>
        <div className="result-metric"><span className="metric-icon gold-bg"><CircleHelp size={16} /></span><strong>{result.unanswered}</strong><span>Skipped</span></div>
        <div className="result-metric"><span className="metric-icon violet-bg"><Timer size={16} /></span><strong>{formatTime(result.elapsed)}</strong><span>Time taken</span></div>
      </section>
      <section className="review-section">
        <div className="review-heading"><div><span className="eyebrow"><BookOpen size={13} /> YOUR ANSWER SHEET</span><h2>Review the route.</h2></div><span className="review-summary">{runQuestions.length} questions</span></div>
        <div className="review-list">
          {runQuestions.map((question, index) => {
            const chosen = answers[question.id]
            const correct = chosen === question.answerIndex
            return (
              <details className={`review-item ${chosen === undefined ? 'unanswered' : correct ? 'correct' : 'incorrect'}`} key={question.id}>
                <summary>
                  <span className="review-status">{chosen === undefined ? <CircleHelp size={16} /> : correct ? <CheckCircle2 size={17} /> : <X size={16} />}</span>
                  <span className="review-question"><small>QUESTION {String(index + 1).padStart(2, '0')} · NOTES {String(question.lesson).padStart(2, '0')}</small><strong>{question.prompt}</strong></span>
                  <ChevronDown className="review-chevron" size={17} />
                </summary>
                <div className="review-answer-body">
                  <div className="review-answer-line"><span>Your answer</span><strong>{chosen === undefined ? 'Not answered' : question.options[chosen]}</strong></div>
                  <div className="review-answer-line correct-answer-line"><span>Correct answer</span><strong>{question.options[question.answerIndex]}</strong></div>
                  <p>{question.explanation}</p>
                </div>
              </details>
            )
          })}
        </div>
      </section>
      <footer className="site-footer"><span>STUDY ROUTE <span className="footer-dot">/</span> PROFESSIONAL COMPUTING</span><span>Your progress stays on this device.</span></footer>
    </main>
  )
}

function FinishDialog({ unanswered, onCancel, onConfirm }) {
  return (
    <div className="dialog-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onCancel()}>
      <section className="finish-dialog" role="dialog" aria-modal="true" aria-labelledby="finish-title">
        <button className="dialog-close" onClick={onCancel} aria-label="Close"><X size={18} /></button>
        <span className="dialog-icon"><Flag size={21} /></span>
        <h2 id="finish-title">Ready to wrap up?</h2>
        <p>{unanswered ? `You still have ${unanswered} unanswered question${unanswered === 1 ? '' : 's'}. You can finish now or go back and fill them in.` : 'You’ve answered every question in this session.'}</p>
        <div className="dialog-actions"><button className="secondary-button" onClick={onCancel}>Keep going</button><button className="primary-button" onClick={onConfirm}>Finish quiz <ArrowRight size={15} /></button></div>
      </section>
    </div>
  )
}

function ArrowDownRightIcon({ size = 16 }) {
  return <ArrowRight size={size} className="arrow-down-right" />
}
function ShieldCheckIcon({ size = 15 }) {
  return <CheckCircle2 size={size} />
}

export default function App() {
  const [selectedLesson, setSelectedLesson] = useState('all')
  const [timerEnabled, setTimerEnabled] = useState(true)
  const [durationMinutes, setDurationMinutes] = useState(10)
  const [questionCount, setQuestionCount] = useState(10)
  const [phase, setPhase] = useState('home')
  const [runQuestions, setRunQuestions] = useState([])
  const [currentIndex, setCurrentIndex] = useState(0)
  const [answers, setAnswers] = useState({})
  const [timeLeft, setTimeLeft] = useState(0)
  const [startedAt, setStartedAt] = useState(null)
  const [result, setResult] = useState(null)
  const [showFinishDialog, setShowFinishDialog] = useState(false)
  const [stats, setStats] = useState(readStats)
  const completedRef = useRef(false)

  const selectLesson = useCallback((lessonId) => {
    setSelectedLesson(lessonId)
    const available = lessonId === 'all' ? TOTAL_QUESTIONS : LESSON_COUNTS[lessonId]
    setQuestionCount((previous) => previous !== 'all' && Number(previous) > available ? 'all' : previous)
  }, [])

  const startQuiz = useCallback(() => {
    const pool = selectedLesson === 'all' ? questions : questions.filter((question) => question.lesson === selectedLesson)
    const randomized = shuffle(pool)
    const count = questionCount === 'all' ? pool.length : Math.min(Number(questionCount), pool.length)
    const selected = randomized.slice(0, count)
    if (!selected.length) return
    setRunQuestions(selected)
    setAnswers({})
    setCurrentIndex(0)
    setResult(null)
    setShowFinishDialog(false)
    completedRef.current = false
    setStartedAt(Date.now())
    setTimeLeft(timerEnabled ? durationMinutes * 60 : 0)
    setPhase('quiz')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }, [selectedLesson, questionCount, timerEnabled, durationMinutes])

  const finishQuiz = useCallback((expired = false) => {
    if (completedRef.current) return
    completedRef.current = true
    const correct = runQuestions.reduce((sum, question) => sum + (answers[question.id] === question.answerIndex ? 1 : 0), 0)
    const unanswered = runQuestions.reduce((sum, question) => sum + (answers[question.id] === undefined ? 1 : 0), 0)
    const elapsed = startedAt ? Math.max(0, Math.floor((Date.now() - startedAt) / 1000)) : 0
    const nextResult = { correct, total: runQuestions.length, unanswered, incorrect: runQuestions.length - correct - unanswered, elapsed, expired }
    setResult(nextResult)
    setShowFinishDialog(false)
    setPhase('results')
    setStats((previous) => {
      const percent = runQuestions.length ? Math.round((correct / runQuestions.length) * 100) : 0
      const lessonKey = selectedLesson === 'all' ? 'all' : String(selectedLesson)
      const previousLesson = previous.byLesson?.[lessonKey] || { bestScore: 0, sessions: 0 }
      const next = {
        sessions: previous.sessions + 1,
        bestScore: Math.max(previous.bestScore, percent),
        lastScore: percent,
        byLesson: {
          ...previous.byLesson,
          [lessonKey]: { bestScore: Math.max(previousLesson.bestScore || 0, percent), sessions: (previousLesson.sessions || 0) + 1 },
        },
      }
      try { window.localStorage.setItem('study-route-stats', JSON.stringify(next)) } catch { /* local storage is optional */ }
      return next
    })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }, [runQuestions, answers, startedAt, selectedLesson])

  useEffect(() => {
    if (phase !== 'quiz' || !timerEnabled) return undefined
    const interval = window.setInterval(() => setTimeLeft((remaining) => Math.max(0, remaining - 1)), 1000)
    return () => window.clearInterval(interval)
  }, [phase, timerEnabled])

  useEffect(() => {
    if (phase === 'quiz' && timerEnabled && timeLeft === 0) finishQuiz(true)
  }, [phase, timerEnabled, timeLeft, finishQuiz])

  const goHome = () => {
    setPhase('home')
    setShowFinishDialog(false)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  const requestFinish = () => {
    const unanswered = runQuestions.filter((question) => answers[question.id] === undefined).length
    if (unanswered > 0) setShowFinishDialog(true)
    else finishQuiz(false)
  }
  const exitQuiz = () => {
    setShowFinishDialog(false)
    setPhase('home')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="app-shell">
      <Header phase={phase} onHome={goHome} onExit={exitQuiz} />
      {phase === 'home' && (
        <Home
          selectedLesson={selectedLesson}
          setSelectedLesson={selectLesson}
          timerEnabled={timerEnabled}
          setTimerEnabled={setTimerEnabled}
          durationMinutes={durationMinutes}
          setDurationMinutes={setDurationMinutes}
          questionCount={questionCount}
          setQuestionCount={setQuestionCount}
          onStart={startQuiz}
          stats={stats}
        />
      )}
      {phase === 'quiz' && runQuestions.length > 0 && (
        <Quiz
          runQuestions={runQuestions}
          currentIndex={currentIndex}
          setCurrentIndex={setCurrentIndex}
          answers={answers}
          setAnswers={setAnswers}
          timerEnabled={timerEnabled}
          setTimerEnabled={setTimerEnabled}
          timeLeft={timeLeft}
          onRequestFinish={requestFinish}
          onExit={exitQuiz}
          durationMinutes={durationMinutes}
        />
      )}
      {phase === 'results' && result && (
        <Results result={result} runQuestions={runQuestions} answers={answers} onRetake={startQuiz} onHome={goHome} />
      )}
      {showFinishDialog && <FinishDialog unanswered={runQuestions.filter((question) => answers[question.id] === undefined).length} onCancel={() => setShowFinishDialog(false)} onConfirm={() => finishQuiz(false)} />}
    </div>
  )
}
