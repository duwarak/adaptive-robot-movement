# From motion to a test of motor effectiveness

The horizontal links satisfy the planar manipulator equation. The control input $u$ is issued in N m, $A$ is the diagonal matrix of remaining motor gains, and $d$ is an external torque. The two terms on the right enter the same dynamics.

$$
M(q)\ddot q+c(q,\dot q)=Au+d .
$$

Consequently, $(A+\Delta)u+(d-\Delta u)=Au+d$. This predicts identical measured motion if the initial state and control law are matched. [Paired MuJoCo test](../experiments/E23/README.md)

A second channel in the development experiment samples MuJoCo's native motor force after stepping, adds independent simulated Gaussian error and records it separately from external generalized force. For the scalar shoulder motor in an excited window,

$$
z_k=a u_k+\epsilon_k,\qquad \epsilon_k\sim\mathcal{N}(0,\sigma^2).
$$

$$
\widehat a=\frac{\sum_k u_k z_k}{\sum_k u_k^2},\qquad
\operatorname{Var}(\widehat a\mid u)=\frac{\sigma^2}{\sum_k u_k^2}.
$$

The first expression estimates delivered torque per unit command. The second explains why weak excitation makes a precise answer impossible. The experiment uses $\sigma=0.05$ N m and 60-sample non-overlapping windows. It excludes command energy below $0.15$ in squared N m. It calls a motor weak when the upper normal 95% bound is below 0.8. The motion threshold uses the final in-window motion estimate below 0.8. These two alarm rules have different uncertainty models. Sensor bias, miscalibration, colored noise and a physical torque sensor remain untested. [Measured coverage](../evidence/analysis/sensors.csv) · [Implementation](../adaptive_robot/studies.py)

DAgger alternates collection and fitting. A student issues an action in MuJoCo. The computed-torque expert independently labels that visited state. The next fit minimizes squared torque error over all previously collected labels.

$$
\mathcal D_{i+1}=\mathcal D_i\cup\{(x,\pi_{\rm expert}(x)):\ x\text{ visited by }\pi_i\}.
$$

The control group visits teacher states in the same rounds. Both groups have 3,200 initial examples, add 800 in each round, and finish with 4,800. The objective predicts two bounded expert commands from ten state and reference features. The final actuator clamp applies to student output in the simulator. Evaluation uses three held-out trajectories for each of three training seeds. [Training code](../adaptive_robot/learning.py) · [All six fits](../evidence/learning/)

A force ceiling and reduced gain change different portions of the actuator response. If $L$ is the healthy command limit, these two examples give different motor torques even when they share a peak magnitude.

$$
\tau_{\rm gain}=0.5u,\qquad
\tau_{\rm ceiling}=\operatorname{clip}(u,-0.5L,0.5L).
$$

For commands inside the reduced ceiling, the ceiling model still delivers the full request. A third model adds a 40 ms first-order lag and reduces its ceiling linearly with absolute shoulder speed up to 8 rad/s. All three share the planar arm and PD feedback. These are model comparisons with prescribed parameters. [Native motor measurements](../evidence/mechanics/actuators.csv)

The development PID uses proportional and derivative feedback plus the integral of position error. Conditional integration freezes accumulation while the proposed command saturates in the error direction. The robust comparator adds a bounded smooth function of position and velocity error to the nominal computed-torque law. Gains for PID are selected on seeds 401 and 402. All six controllers then face the same gain × speed grid on seeds 501–503. [Tuning scores](../evidence/mechanics/tuning.csv) · [Matched results](../evidence/mechanics/factorial.csv)
