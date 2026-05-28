FROM ubuntu:22.04

# Evitar prompts interactivos durante la instalación
ENV DEBIAN_FRONTEND=noninteractive

# Instalar dependencias necesarias: compiladores, MPI y SSH
RUN apt-get update && apt-get install -y \
    build-essential \
    openmpi-bin \
    openmpi-common \
    libopenmpi-dev \
    openssh-server \
    make \
    valgrind \
    sudo \
    && rm -rf /var/lib/apt/lists/*

# Configurar el servidor SSH
RUN mkdir /var/run/sshd
RUN echo 'root:mpi' | chpasswd
# Permitir acceso root (para facilidad en el entorno de pruebas local)
RUN sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config
# Deshabilitar PAM para SSH
RUN sed -i 's/UsePAM yes/UsePAM no/' /etc/ssh/sshd_config

# Configurar SSH sin contraseña (passwordless SSH entre contenedores)
RUN ssh-keygen -t rsa -f /root/.ssh/id_rsa -q -N ""
RUN cp /root/.ssh/id_rsa.pub /root/.ssh/authorized_keys

# Evitar la confirmación de firmas de host al conectar por primera vez
RUN echo "Host *\n    StrictHostKeyChecking no\n    UserKnownHostsFile /dev/null\n    LogLevel ERROR" > /root/.ssh/config
RUN chmod 600 /root/.ssh/config /root/.ssh/authorized_keys

# Establecer OpenMPI para que pueda correr como root
ENV OMPI_ALLOW_RUN_AS_ROOT=1
ENV OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1

WORKDIR /workspace

# Iniciar el daemon SSH y mantener el contenedor vivo
CMD ["/usr/sbin/sshd", "-D"]