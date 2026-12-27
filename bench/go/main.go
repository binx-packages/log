// The time of one line with zap, zerolog and logrus, for bench/run.py:
// bench <library> <case> <lines> <goroutines> <file, or - for the error output> <direct or buffered>
package main

import (
	"bufio"
	"fmt"
	"io"
	"os"
	"strconv"
	"sync"
	"time"

	"github.com/rs/zerolog"
	"github.com/sirupsen/logrus"
	"go.uber.org/zap"
	"go.uber.org/zap/zapcore"
)

// A bufio.Writer that many goroutines may use.
type shared struct {
	mu sync.Mutex
	w  *bufio.Writer
}

func (s *shared) Write(p []byte) (int, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.w.Write(p)
}

func main() {
	library, what := os.Args[1], os.Args[2]
	n, _ := strconv.Atoi(os.Args[3])
	workers, _ := strconv.Atoi(os.Args[4])
	out := os.Stderr
	if os.Args[5] != "-" {
		f, err := os.OpenFile(os.Args[5], os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o644)
		if err != nil {
			panic(err)
		}
		out = f
	}
	buffered := os.Args[6] == "buffered"
	end := func() {}
	var to io.Writer = out
	if buffered && library != "zap" {
		s := &shared{w: bufio.NewWriterSize(out, 256<<10)}
		to, end = s, func() { s.w.Flush() }
	}

	var plain, below func()
	var five func(i int)
	switch library {
	case "zap":
		config := zap.NewProductionEncoderConfig()
		config.EncodeTime = zapcore.ISO8601TimeEncoder
		var sync zapcore.WriteSyncer = zapcore.Lock(out)
		if buffered {
			b := &zapcore.BufferedWriteSyncer{WS: out}
			sync, end = b, func() { b.Stop() }
		}
		l := zap.New(zapcore.NewCore(zapcore.NewJSONEncoder(config), sync, zap.InfoLevel))
		plain = func() { l.Info("order placed") }
		below = func() { l.Debug("order placed") }
		five = func(i int) {
			l.Info("order placed", zap.Int("order", i), zap.String("city", "Laval"), zap.Int("items", 3),
				zap.Bool("paid", true), zap.String("customer", "cust_81"))
		}
	case "zerolog":
		zerolog.TimeFieldFormat = "2006-01-02T15:04:05.000Z07:00"
		l := zerolog.New(to).Level(zerolog.InfoLevel).With().Timestamp().Logger()
		plain = func() { l.Info().Msg("order placed") }
		below = func() { l.Debug().Msg("order placed") }
		five = func(i int) {
			l.Info().Int("order", i).Str("city", "Laval").Int("items", 3).Bool("paid", true).
				Str("customer", "cust_81").Msg("order placed")
		}
	case "logrus":
		l := logrus.New()
		l.SetOutput(to)
		l.SetFormatter(&logrus.JSONFormatter{})
		plain = func() { l.Info("order placed") }
		below = func() { l.Debug("order placed") }
		five = func(i int) {
			l.WithFields(logrus.Fields{"order": i, "city": "Laval", "items": 3, "paid": true, "customer": "cust_81"}).
				Info("order placed")
		}
	}

	var wg sync.WaitGroup
	start := time.Now()
	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for i := 0; i < n/workers; i++ {
				switch what {
				case "plain":
					plain()
				case "five":
					five(i)
				default:
					below()
				}
			}
		}()
	}
	wg.Wait()
	end()
	fmt.Println(float64(time.Since(start).Nanoseconds()) / float64(n))
}
