const connect = require('connect')
const app = connect()

app.use((req, res, next) => {
  console.log('->1 middleware')
  next()
  console.log('<-1 middleware after next')
})

app.use((req, res, next) => {
  setTimeout(() => {
    try {
      throw new Error('test error')
    } catch (err) {
      next(err)
    }
  }, 100)
})

app.use(function onerror(err, req, res, next) {
  console.log('catch error')
  res.statusCode = 500
  res.end('Something went wrong')
})

app.listen(4300, '127.0.0.1')
