import { createContext, useCallback, useContext, useMemo, useReducer } from 'react'
import * as jobsService from '../../services/jobsService.js'

const JobsContext = createContext(null)

const initialState = {
  jobsById: {},
  jobIds: [],
  activeJobId: null,
  lastError: null
}

function upsertJob(state, job) {
  const exists = Boolean(state.jobsById[job.id])

  return {
    ...state,
    jobsById: {
      ...state.jobsById,
      [job.id]: job
    },
    jobIds: exists
      ? state.jobIds
      : [job.id, ...state.jobIds.filter((id) => id !== job.id)]
  }
}

function jobsReducer(state, action) {
  switch (action.type) {
    case 'JOBS/UPSERT':
      return upsertJob(state, action.job)
    case 'JOBS/UPSERT_MANY': {
      let next = state
      for (const job of action.jobs) next = upsertJob(next, job)
      return next
    }
    case 'JOBS/SET_ACTIVE':
      return { ...state, activeJobId: action.jobId }
    case 'JOBS/SET_ERROR':
      return { ...state, lastError: action.error }
    default:
      return state
  }
}

export function JobsProvider({ children }) {
  const [state, dispatch] = useReducer(jobsReducer, initialState)

  const submitJob = useCallback(async ({ type, input }) => {
    dispatch({ type: 'JOBS/SET_ERROR', error: null })

    try {
      const job = await jobsService.submitJob({ type, input })
      dispatch({ type: 'JOBS/UPSERT', job })
      dispatch({ type: 'JOBS/SET_ACTIVE', jobId: job.id })
      return job
    } catch (err) {
      dispatch({ type: 'JOBS/SET_ERROR', error: err?.message || String(err) })
      throw err
    }
  }, [])

  const refreshJob = useCallback(async (jobId) => {
    try {
      const job = await jobsService.getJob(jobId)
      dispatch({ type: 'JOBS/UPSERT', job })
      return job
    } catch (err) {
      dispatch({ type: 'JOBS/SET_ERROR', error: err?.message || String(err) })
      throw err
    }
  }, [])

  const refreshJobs = useCallback(async () => {
    try {
      const jobs = await jobsService.listJobs()
      dispatch({ type: 'JOBS/UPSERT_MANY', jobs })
      return jobs
    } catch (err) {
      dispatch({ type: 'JOBS/SET_ERROR', error: err?.message || String(err) })
      throw err
    }
  }, [])

  const setActiveJob = useCallback((jobId) => {
    dispatch({ type: 'JOBS/SET_ACTIVE', jobId })
  }, [])

  const actions = useMemo(
    () => ({
      submitJob,
      refreshJob,
      refreshJobs,
      setActiveJob
    }),
    [refreshJob, refreshJobs, setActiveJob, submitJob]
  )

  const value = useMemo(() => ({ state, actions }), [actions, state])

  return <JobsContext.Provider value={value}>{children}</JobsContext.Provider>
}

export function useJobs() {
  const ctx = useContext(JobsContext)
  if (!ctx) throw new Error('useJobs must be used within JobsProvider')
  return ctx
}
