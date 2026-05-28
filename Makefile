# FILE: Makefile
CC = mpicc
CFLAGS = -O3 -march=native -Wall

SRCDIR = src
BINDIR = bin

all: $(BINDIR) $(BINDIR)/mm_serial $(BINDIR)/mm_mpi

$(BINDIR):
	mkdir -p $(BINDIR) results plots

$(BINDIR)/mm_serial: $(SRCDIR)/mm_serial.c $(SRCDIR)/common.h
	gcc -O3 -march=native -Wall -o $@ $<

$(BINDIR)/mm_mpi: $(SRCDIR)/mm_mpi.c $(SRCDIR)/common.h
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -rf $(BINDIR) results/* plots/*

check: all
	mkdir -p results
	mpirun --hostfile hostfile.example -np 3 ./$(BINDIR)/mm_mpi -n 256 -t 1

.PHONY: all clean check
